"""Leitor em streaming para o CSV gigante do Feed de Produto da Shopee."""

from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass
from pathlib import Path

from .agents.importador import slugify
from .config import Settings
from .llm_client import LLMClient
from .schemas import AvaliacaoBruta, LoteEntrada, ProdutoEntrada
from .shopee_discovery import DISCOVERY_SYSTEM_PROMPT, listar_slugs_existentes


@dataclass(frozen=True)
class ItemFeedShopee:
    """Linha filtrada e ranqueada do Feed de Produto da Shopee."""

    itemid: str
    title: str
    description: str
    shop_name: str
    item_rating: float
    shop_rating: float
    likes: int
    discount_pct: float
    category: str
    url: str
    score: float
    slug: str


def _to_float(valor: str | None, default: float = 0.0) -> float:
    try:
        return float((valor or "").strip())
    except ValueError:
        return default


def _to_int(valor: str | None, default: int = 0) -> int:
    try:
        return int(float((valor or "").strip()))
    except ValueError:
        return default


def _normalizar_termos(termos: list[str]) -> list[list[str]]:
    """Converte cada linha de termo em lista de palavras obrigatórias (lowercase)."""
    grupos: list[list[str]] = []
    for linha in termos:
        limpa = linha.strip().lower().replace("-", "")
        if not limpa or limpa.startswith("#"):
            continue
        palavras = [p for p in limpa.split() if len(p) >= 2]
        if palavras:
            grupos.append(palavras)
    return grupos


def filtrar_feed_shopee(
    feed_csv: Path,
    termos: list[str],
    slugs_existentes: set[str] | None = None,
    top_n: int = 5,
    min_item_rating: float = 4.2,
    min_shop_rating: float = 4.5,
    min_likes: int = 5,
) -> list[ItemFeedShopee]:
    """Lê o CSV do Feed Shopee em streaming e retorna os `top_n` melhores itens do nicho."""
    grupos_termos = _normalizar_termos(termos)
    if not grupos_termos:
        return []

    vistos = set(slugs_existentes or set())
    candidatos: list[ItemFeedShopee] = []

    with feed_csv.open("r", encoding="utf-8-sig", newline="", errors="replace") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            title = (row.get("title") or "").strip()
            if not title:
                continue

            title_low = title.lower().replace("-", "")
            if not any(all(p in title_low for p in grupo) for grupo in grupos_termos):
                continue

            item_rating = _to_float(row.get("item_rating"))
            shop_rating = _to_float(row.get("shop_rating"))
            likes = _to_int(row.get("like"))
            if item_rating < min_item_rating or shop_rating < min_shop_rating or likes < min_likes:
                continue

            slug = slugify(title[:65])
            if not slug or slug in vistos:
                continue

            discount = _to_float(row.get("discount_percentage"))
            # Score favorece popularidade (likes) + faixa de dúvidas reais (4.2-4.85) + desconto
            fator_nota = 1.25 if 4.2 <= item_rating <= 4.85 else 0.95
            score = round(math.log10(likes + 1) * (1 + discount / 100.0) * fator_nota, 3)

            url = (row.get("product_short link") or row.get("product_link") or "").strip()
            if not url:
                continue

            vistos.add(slug)
            candidatos.append(
                ItemFeedShopee(
                    itemid=(row.get("itemid") or "").strip(),
                    title=title,
                    description=(row.get("description") or "").strip()[:1200],
                    shop_name=(row.get("shop_name") or "").strip(),
                    item_rating=item_rating,
                    shop_rating=shop_rating,
                    likes=likes,
                    discount_pct=discount,
                    category=(
                        row.get("global_category3")
                        or row.get("global_category2")
                        or "Casa Inteligente"
                    ).strip(),
                    url=url,
                    score=score,
                    slug=slug,
                )
            )

    candidatos.sort(key=lambda item: item.score, reverse=True)
    return candidatos[:top_n]


def importar_feed_shopee_para_fila(
    feed_csv: Path,
    termos: list[str],
    settings: Settings,
    llm: LLMClient,
    top_n: int = 5,
    nicho: str = "Casa Inteligente e Automação",
) -> list[Path]:
    """Seleciona os `top_n` melhores itens do Feed Shopee e grava JSONs em `data/fila/`."""
    slugs_existentes = listar_slugs_existentes(settings)
    itens = filtrar_feed_shopee(
        feed_csv=feed_csv,
        termos=termos,
        slugs_existentes=slugs_existentes,
        top_n=top_n,
    )
    if not itens:
        return []

    settings.queue_dir.mkdir(parents=True, exist_ok=True)
    gerados: list[Path] = []

    for item in itens:
        if llm.mock:
            lote = LoteEntrada(
                slug=item.slug,
                nicho=nicho,
                palavra_chave_seo=f"{item.title[:50].lower()} vale a pena",
                produto_principal=ProdutoEntrada(
                    id=f"SHP-{item.itemid}",
                    nome=item.title,
                    marca=item.shop_name or "Shopee",
                    categoria=nicho,
                    plataforma_principal="shopee",
                    url_base=item.url,
                    especificacoes_chave=[
                        f"Nota do produto {item.item_rating:.2f} | Loja {item.shop_rating:.2f}",
                        f"Curtidas: {item.likes} | Desconto: {item.discount_pct:.0f}%",
                    ],
                    avaliacoes=[
                        AvaliacaoBruta(
                            estrelas=3,
                            titulo="Dúvidas de compatibilidade e instalação",
                            resumo_dor="Compradores precisam confirmar medidas, voltagem e requisitos técnicos antes da compra.",
                            compra_verificada=True,
                        )
                    ],
                ),
            )
        else:
            prompt = (
                f"Produto selecionado do Feed Oficial Shopee (score {item.score}):\n"
                f"- Título: {item.title}\n"
                f"- Loja: {item.shop_name} (nota {item.shop_rating})\n"
                f"- Nota do item: {item.item_rating} | Curtidas: {item.likes}\n"
                f"- Categoria: {item.category}\n"
                f"- URL: {item.url}\n"
                f"- Slug sugerido: {item.slug}\n"
                f"- Descrição do anúncio:\n{item.description}\n"
            )
            lote = llm.generate_structured(DISCOVERY_SYSTEM_PROMPT, prompt, LoteEntrada)
            lote = lote.model_copy(
                update={
                    "slug": item.slug,
                    "nicho": nicho,
                    "alternativa_recomendada": None,
                    "produto_principal": lote.produto_principal.model_copy(
                        update={
                            "id": f"SHP-{item.itemid}",
                            "plataforma_principal": "shopee",
                            "url_base": item.url,
                        }
                    ),
                }
            )

        destino = settings.queue_dir / f"{lote.slug}.json"
        destino.write_text(
            json.dumps(lote.model_dump(mode="json"), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        gerados.append(destino)

    return gerados
