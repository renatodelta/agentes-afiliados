"""Descoberta e ranqueamento de produtos Shopee por potencial de cliques e comissão."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

from .agents.importador import slugify
from .config import Settings
from .llm_client import LLMClient
from .schemas import AvaliacaoBruta, LoteEntrada, ProdutoEntrada
from .shopee_api import ShopeeAffiliateClient, ShopeeOferta

DISCOVERY_SYSTEM_PROMPT = """Você é um especialista técnico em produtos de consumo no Brasil.
Dado o nome e dados reais de um produto campeão de vendas na Shopee, gere um LoteEntrada focado nas dúvidas reais de pré-compra e limitações típicas desse tipo de produto (compatibilidade, medidas, energia, instalação, uso no dia a dia).

Regras obrigatórias:
1. Em `avaliacoes`, liste de 4 a 6 pontos críticos realistas (estrelas 1 a 4) representando as dúvidas e gargalos mais comuns desse tipo de produto sem inventar fatos falsos sobre a marca.
2. Mantenha `url_base` exatamente como fornecida.
3. Gere `palavra_chave_seo` com intenção clara de busca no Google (ex.: "<produto> vale a pena" ou "<produto> precisa de neutro").
4. Gere `slug` limpo em kebab-case."""


@dataclass(frozen=True)
class OfertaRanqueada:
    """Oferta da Shopee com score de potencial de clique e comissão."""

    oferta: ShopeeOferta
    score: float
    slug: str


def calcular_score_atratividade(oferta: ShopeeOferta) -> float:
    """Calcula score combinando demanda (vendas), comissão e faixa ideal de avaliação."""
    if oferta.vendas <= 0 or oferta.avaliacao_media < 3.8:
        return 0.0

    fator_demanda = math.log10(oferta.vendas + 1)
    fator_comissao = max(oferta.comissao_pct, 0.5)
    # Produtos entre 4.2 e 4.8 têm alto giro e dúvidas reais relevantes para responder
    fator_nota = 1.25 if 4.2 <= oferta.avaliacao_media <= 4.8 else 0.9
    return round(fator_demanda * fator_comissao * fator_nota, 3)


def listar_slugs_existentes(settings: Settings) -> set[str]:
    """Coleta slugs já na fila, processados ou publicados no blog para evitar repetição."""
    slugs: set[str] = set()
    for pasta in (settings.queue_dir, settings.processed_dir, settings.blog_export_dir):
        if not pasta.exists():
            continue
        for arq in pasta.iterdir():
            if arq.suffix in {".json", ".md"} and not arq.stem.endswith(("_roteiro", "_instagram")):
                slugs.add(arq.stem)
    return slugs


def ranquear_ofertas(
    ofertas: list[ShopeeOferta],
    slugs_existentes: set[str] | None = None,
    top_n: int = 5,
) -> list[OfertaRanqueada]:
    """Filtra ofertas inéditas e ordena do maior para o menor score de atratividade."""
    vistos = set(slugs_existentes or set())
    ranqueadas: list[OfertaRanqueada] = []

    for oferta in ofertas:
        slug = slugify(oferta.nome[:65])
        if not slug or slug in vistos:
            continue
        score = calcular_score_atratividade(oferta)
        if score <= 0:
            continue
        vistos.add(slug)
        ranqueadas.append(OfertaRanqueada(oferta=oferta, score=score, slug=slug))

    ranqueadas.sort(key=lambda item: item.score, reverse=True)
    return ranqueadas[:top_n]


def enfileirar_melhor_oferta_shopee(
    termos: list[str],
    settings: Settings,
    llm: LLMClient,
    limite_por_termo: int = 10,
) -> Path | None:
    """Busca ofertas na Shopee Open API para os termos e enfileira a de maior score."""
    client = ShopeeAffiliateClient(settings)
    todas_ofertas: list[ShopeeOferta] = []
    for termo in termos:
        termo_limpo = termo.strip()
        if termo_limpo and not termo_limpo.startswith("#"):
            todas_ofertas.extend(client.search_products(termo_limpo, limit=limite_por_termo))

    slugs_existentes = listar_slugs_existentes(settings)
    melhores = ranquear_ofertas(todas_ofertas, slugs_existentes=slugs_existentes, top_n=1)
    if not melhores:
        return None

    escolhida = melhores[0]
    oferta = escolhida.oferta
    url_afiliado = oferta.url_afiliado or oferta.url_produto
    if "s.shopee.com.br" not in url_afiliado and oferta.url_produto:
        url_afiliado = client.generate_short_link(oferta.url_produto, sub_ids=[escolhida.slug[:20]])

    if llm.mock:
        lote = LoteEntrada(
            slug=escolhida.slug,
            nicho="Casa Inteligente e Automação",
            palavra_chave_seo=f"{oferta.nome[:50].lower()} vale a pena",
            produto_principal=ProdutoEntrada(
                id=f"SHP-{oferta.item_id}",
                nome=oferta.nome,
                marca=oferta.marca or "Shopee",
                categoria="Casa Inteligente",
                plataforma_principal="shopee",
                url_base=url_afiliado,
                especificacoes_chave=[
                    f"Avaliação média {oferta.avaliacao_media:.1f} ({oferta.vendas} vendas)",
                    f"Comissão estimada {oferta.comissao_pct:.1f}%",
                ],
                avaliacoes=[
                    AvaliacaoBruta(
                        estrelas=3,
                        titulo="Dúvida de compatibilidade antes da compra",
                        resumo_dor="Compradores precisam confirmar medidas, voltagem ou padrão de conexão antes de instalar.",
                        compra_verificada=True,
                    )
                ],
            ),
        )
    else:
        prompt = (
            f"Produto Shopee selecionado (score {escolhida.score}):\n"
            f"- Nome: {oferta.nome}\n"
            f"- Loja/Marca: {oferta.marca}\n"
            f"- Nota média: {oferta.avaliacao_media}\n"
            f"- Vendas: {oferta.vendas}\n"
            f"- URL afiliado: {url_afiliado}\n"
            f"- Slug sugerido: {escolhida.slug}\n"
        )
        lote = llm.generate_structured(DISCOVERY_SYSTEM_PROMPT, prompt, LoteEntrada)
        lote = lote.model_copy(
            update={
                "slug": escolhida.slug,
                "produto_principal": lote.produto_principal.model_copy(
                    update={"plataforma_principal": "shopee", "url_base": url_afiliado}
                ),
            }
        )

    settings.queue_dir.mkdir(parents=True, exist_ok=True)
    destino = settings.queue_dir / f"{lote.slug}.json"
    destino.write_text(
        json.dumps(lote.model_dump(mode="json"), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return destino
