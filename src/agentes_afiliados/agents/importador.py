"""Agente Importador: converte texto bruto ou CSV em LoteEntrada pronto para a fila."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from urllib.parse import urlparse

from ..config import Settings
from ..llm_client import LLMClient
from ..schemas import AvaliacaoBruta, LoteEntrada, Plataforma, ProdutoEntrada
from ..shopee_api import ShopeeAffiliateClient

SYSTEM_PROMPT = """Você é um estruturador de dados de produtos e avaliações para um sistema de análises técnicas de pré-compra.
A partir de um texto bruto (anúncio, especificações e comentários de compradores), você deve extrair e retornar um objeto LoteEntrada válido em português do Brasil.

Regras obrigatórias:
1. NUNCA copie avaliações palavra por palavra: sintetize cada queixa ou elogio em `resumo_dor` de forma objetiva e original.
2. Priorize avaliações de 1 a 4 estrelas que revelem defeitos reais, limitações, compatibilidade ou erros de uso.
3. Gere um `slug` limpo em kebab-case (apenas letras minúsculas, números e hífens).
4. Mantenha `url_base` exatamente como fornecida no texto de entrada, sem inventar URLs.
5. Defina `plataforma_principal` como "amazon" ou "shopee" conforme a URL do produto principal.
"""


def slugify(texto: str) -> str:
    """Converte um título ou nome em slug kebab-case seguro para arquivos e URLs."""
    limpo = texto.lower().strip()
    limpo = re.sub(r"[^a-z0-9\s-]", "", limpo)
    limpo = re.sub(r"[\s_-]+", "-", limpo).strip("-")
    return limpo or "produto-sem-slug"


def detectar_plataforma(url: str) -> Plataforma:
    """Infere a plataforma ('amazon' ou 'shopee') a partir do domínio da URL."""
    host = urlparse(url).netloc.lower()
    if "shopee" in host or "shope.ee" in host:
        return "shopee"
    return "amazon"


def _enriquecer_links_shopee(lote: LoteEntrada, settings: Settings) -> LoteEntrada:
    """Converte URLs completas da Shopee em short links oficiais se Open API estiver configurada."""
    client = ShopeeAffiliateClient(settings)
    if not client.is_configured:
        return lote

    def _maybe_shorten(produto: ProdutoEntrada) -> ProdutoEntrada:
        host = urlparse(produto.url_base).netloc.lower()
        if produto.plataforma_principal == "shopee" and host not in {"s.shopee.com.br", "shope.ee"}:
            short_url = client.generate_short_link(produto.url_base, sub_ids=[lote.slug[:20]])
            return produto.model_copy(update={"url_base": short_url})
        return produto

    principal = _maybe_shorten(lote.produto_principal)
    alternativa = (
        _maybe_shorten(lote.alternativa_recomendada) if lote.alternativa_recomendada else None
    )
    return lote.model_copy(
        update={
            "produto_principal": principal,
            "alternativa_recomendada": alternativa,
        }
    )


def importar_texto_para_lote(
    texto_bruto: str,
    llm: LLMClient,
    settings: Settings,
    nicho_padrao: str = "Casa Inteligente e Automação",
) -> LoteEntrada:
    """Converte texto livre com dados do produto e avaliações em um LoteEntrada validado."""
    if llm.mock:
        primeira_linha = next(
            (ln.strip() for ln in texto_bruto.splitlines() if ln.strip()),
            "Produto Importado",
        )
        urls = re.findall(r"https?://\S+", texto_bruto)
        url_principal = urls[0] if urls else "https://www.amazon.com.br/dp/EXEMPLO"
        plataforma = detectar_plataforma(url_principal)
        slug = slugify(primeira_linha[:60])
        lote = LoteEntrada(
            slug=slug,
            nicho=nicho_padrao,
            palavra_chave_seo=primeira_linha[:80].lower(),
            produto_principal=ProdutoEntrada(
                id=f"IMP-{slug[:12].upper()}",
                nome=primeira_linha[:100],
                marca="Genérica",
                categoria=nicho_padrao,
                plataforma_principal=plataforma,
                url_base=url_principal,
                especificacoes_chave=["Extraído em modo mock"],
                avaliacoes=[
                    AvaliacaoBruta(
                        estrelas=2,
                        titulo="Limitação de uso relatada",
                        resumo_dor="Compradores relatam necessidade de verificar compatibilidade antes da compra.",
                        compra_verificada=True,
                    )
                ],
            ),
        )
        return _enriquecer_links_shopee(lote, settings)

    user_prompt = (
        f"Nicho padrão sugerido: {nicho_padrao}\n\n"
        f"Texto bruto do produto e avaliações:\n{texto_bruto}"
    )
    lote = llm.generate_structured(SYSTEM_PROMPT, user_prompt, LoteEntrada)
    return _enriquecer_links_shopee(lote, settings)


def importar_csv_para_fila(
    csv_path: Path,
    llm: LLMClient,
    settings: Settings,
    queue_dir: Path | None = None,
) -> list[Path]:
    """Lê um CSV de produtos/avaliações e grava os JSONs estruturados na pasta de fila."""
    destino = queue_dir or settings.queue_dir
    destino.mkdir(parents=True, exist_ok=True)
    gerados: list[Path] = []

    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for idx, row in enumerate(reader, start=1):
            nome = (row.get("nome") or "").strip()
            url = (row.get("url") or "").strip()
            avaliacoes = (row.get("avaliacoes_brutas") or "").strip()
            if not nome and not avaliacoes:
                continue

            bloco = "\n".join(
                [
                    f"Produto: {nome}",
                    f"Marca: {(row.get('marca') or '').strip()}",
                    f"URL Principal: {url}",
                    f"Palavra-chave SEO: {(row.get('palavra_chave_seo') or nome).strip()}",
                    f"Especificações: {(row.get('especificacoes') or '').strip()}",
                    f"Avaliações 1-4 estrelas:\n{avaliacoes}",
                    (
                        f"Alternativa B: {row.get('alternativa_nome', '').strip()} | "
                        f"URL: {row.get('alternativa_url', '').strip()}"
                        if row.get("alternativa_url")
                        else ""
                    ),
                ]
            ).strip()

            nicho = (row.get("nicho") or "Casa Inteligente e Automação").strip()
            lote = importar_texto_para_lote(bloco, llm=llm, settings=settings, nicho_padrao=nicho)
            arquivo = destino / f"{lote.slug or f'item-{idx}'}.json"
            arquivo.write_text(
                json.dumps(lote.model_dump(mode="json"), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            gerados.append(arquivo)

    return gerados
