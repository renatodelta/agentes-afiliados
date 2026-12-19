"""Agente 01: Coletor e Normalizador de avaliações e links de afiliado."""

from __future__ import annotations

from collections import Counter
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from ..config import Settings
from ..schemas import EntradaNormalizada, LoteEntrada, Plataforma


def build_affiliate_url(url_base: str, plataforma: Plataforma, settings: Settings) -> str:
    """Anexa os parâmetros de afiliado da plataforma preservando a URL limpa."""
    parsed = urlparse(url_base)
    params = dict(parse_qsl(parsed.query))

    if plataforma == "amazon":
        params["tag"] = settings.amazon_affiliate_tag
    elif plataforma == "shopee":
        host = parsed.netloc.lower()
        # Links encurtados pessoais (s.shopee.com.br) já carregam o rastreamento no redirect;
        # já templates an_redir precisam dos parâmetros de afiliado anexados.
        if host == "s.shopee.com.br" or (host == "shope.ee" and "an_redir" not in parsed.path.lower()):
            return url_base
        for k, v in parse_qsl(settings.shopee_affiliate_params):
            params[k] = v

    new_query = urlencode(params)
    return urlunparse(parsed._replace(query=new_query))


def executar_coletor(lote: LoteEntrada, settings: Settings) -> EntradaNormalizada:
    """Normaliza entrada, calcula distribuição de notas e prioriza avaliações 1-4 estrelas."""
    avaliacoes = lote.produto_principal.avaliacoes
    contagem = Counter(av.estrelas for av in avaliacoes)
    distribuicao = {estrela: contagem.get(estrela, 0) for estrela in range(1, 6)}

    # Prioriza avaliações de 1 a 4 estrelas (ordenadas da menor nota para a maior)
    criticas = sorted(
        [av for av in avaliacoes if av.estrelas <= 4],
        key=lambda av: av.estrelas,
    )

    url_principal = build_affiliate_url(
        lote.produto_principal.url_base,
        lote.produto_principal.plataforma_principal,
        settings,
    )

    url_alternativa = None
    if lote.alternativa_recomendada is not None:
        url_alternativa = build_affiliate_url(
            lote.alternativa_recomendada.url_base,
            lote.alternativa_recomendada.plataforma_principal,
            settings,
        )

    return EntradaNormalizada(
        slug=lote.slug,
        nicho=lote.nicho,
        palavra_chave_seo=lote.palavra_chave_seo,
        produto_principal=lote.produto_principal,
        alternativa_recomendada=lote.alternativa_recomendada,
        distribuicao_estrelas_principal=distribuicao,
        amostra_critica_principal=criticas,
        url_afiliado_principal=url_principal,
        url_afiliado_alternativa=url_alternativa,
    )
