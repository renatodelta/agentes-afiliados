"""Agente 03: Redator (gera guia técnico SEO de pré-compra + roteiro curto + post Instagram)."""

from __future__ import annotations

import json

from ..llm_client import LLMClient
from ..schemas import (
    ConteudoGerado,
    DossieAnalise,
    EntradaNormalizada,
    PostInstagram,
    RoteiroCurto,
)

SYSTEM_PROMPT = """Você é um especialista prático que ajuda compradores reais a não errarem na compra (conteúdo na veia, direto ao ponto).
Regras obrigatórias:
1. Tom direto, prático e honesto — zero enrolação e zero clichês de IA ("no mundo atual", "revolucionário", "vale cada centavo"). NUNCA use o termo "anti-arrependimento" ou "anti arrependimento" em títulos, textos, roteiros ou legendas.
2. Use português natural e corretíssimo: NUNCA copie títulos de anúncio em CAIXA ALTA ou com erros de digitação da loja. Crie um título H1 focado em intenção de busca (ex.: "<Produto>: vale a pena? Pontos críticos e para quem serve").
3. Responda às dúvidas reais de quem está prestes a comprar (compatibilidade, medidas, instalação, consumo, limitações reais).
4. NUNCA coloque preços estáticos (ex.: "R$ 199,00") no texto. Use faixas relativas ou diga "confira o preço atualizado".
5. Seja discreto e editorial nos links de afiliado: NUNCA repita o nome da loja (ex.: evite ficar dizendo "na Shopee") e não use chamadas agressivas. No texto, use links sutis com `target="_blank" rel="sponsored noopener noreferrer"`. No final do artigo, inclua uma caixa discreta no formato:
   `<aside class="article-tools-box"><h3 class="article-tools-title">Opções analisadas neste guia</h3><p class="article-tools-subtitle">...</p><div class="article-tools-grid"><div class="article-tool-card"><div><h4>Nome limpo</h4><p>Resumo curto de uso.</p></div><a href="URL" target="_blank" rel="sponsored noopener noreferrer">Conferir oferta →</a></div></div><p class="article-tools-note">Links de afiliado: podemos receber uma pequena comissão por compras qualificadas, sem custo adicional para você.</p></aside>`
6. Estruture o artigo com: Veredito Rápido, Principais Problemas e Como Evitar (tabela comparando Problema Real x Como Resolver ou Evitar), Para Quem Serve / Não Serve, Alternativa Recomendada (com critérios técnicos claros), FAQ respondendo às dúvidas reais sem rodeios e a caixa discreta `.article-tools-box` no final.
7. Gere também:
   - `roteiro_curto` (30-45s) para Reels/TikTok/Shorts;
   - `post_instagram` com 5 a 7 slides curtos de carrossel + legenda útil que incentiva comentários (ex.: "Comente QUERO para receber o link no Direct ou acesse na bio: raioxdacompra.online") sem colocar hashtags dentro da `legenda` (coloque as hashtags apenas no campo `hashtags`)."""


def _mock_conteudo(entrada: EntradaNormalizada, dossie: DossieAnalise) -> ConteudoGerado:
    prod_a = entrada.produto_principal
    prod_b = entrada.alternativa_recomendada
    url_a = entrada.url_afiliado_principal
    url_b = entrada.url_afiliado_alternativa or url_a

    linhas_tabela = "\n".join(
        f"| {q.categoria} | {q.frequencia_estimada.capitalize()} | {q.tipo_problema.replace('_', ' ')} | {q.como_evitar_ou_resolver} |"
        for q in dossie.queixas_agrupadas
    )
    serve_md = "\n".join(f"- {item}" for item in dossie.para_quem_serve)
    nao_serve_md = "\n".join(f"- {item}" for item in dossie.para_quem_nao_serve)
    faq_md = "\n".join(
        f"### {pergunta}\nConsulte as especificações elétricas e medidas da sua caixa antes da instalação para evitar incompatibilidades.\n"
        for pergunta in dossie.duvidas_frequentes_reais
    )

    bloco_alt = ""
    card_alt = ""
    if prod_b is not None:
        bloco_alt = (
            f"## Alternativa que resolve os principais gargalos: {prod_b.nome}\n\n"
            f"{dossie.motivo_alternativa_b}\n"
        )
        card_alt = (
            f'    <div class="article-tool-card">\n'
            f"      <div>\n"
            f"        <h4>{prod_b.nome}</h4>\n"
            f"        <p>Alternativa indicada para contornar as principais limitações do modelo analisado.</p>\n"
            f"      </div>\n"
            f'      <a href="{url_b}" target="_blank" rel="sponsored noopener noreferrer">Conferir oferta →</a>\n'
            f"    </div>\n"
        )

    artigo = f"""# {prod_a.nome}: Vale a pena? Análise das reclamações reais

**Palavra-chave foco:** `{entrada.palavra_chave_seo}`

## Veredito Rápido
{dossie.veredito_geral} (<a href="{url_a}" target="_blank" rel="sponsored noopener noreferrer">ver especificações do {prod_a.nome}</a>).

## Principais Problemas e Como Evitar

| Categoria | Frequência | Origem | Como evitar ou resolver |
| :--- | :--- | :--- | :--- |
{linhas_tabela}

## Para quem serve (e para quem NÃO serve)

### Vale a pena se você:
{serve_md}

### Evite se você:
{nao_serve_md}

{bloco_alt}
## Perguntas Frequentes (Dúvidas reais de compradores)
{faq_md}

<aside class="article-tools-box">
  <h3 class="article-tools-title">Opções analisadas neste guia</h3>
  <p class="article-tools-subtitle">Conferir especificações e disponibilidade atualizada ajuda a escolher a versão compatível com o seu uso:</p>
  <div class="article-tools-grid">
    <div class="article-tool-card">
      <div>
        <h4>{prod_a.nome}</h4>
        <p>Modelo principal analisado com foco em compatibilidade e uso real.</p>
      </div>
      <a href="{url_a}" target="_blank" rel="sponsored noopener noreferrer">Conferir oferta →</a>
    </div>
{card_alt}  </div>
  <p class="article-tools-note">Links de afiliado: podemos receber uma pequena comissão por compras qualificadas, sem custo adicional para você.</p>
</aside>"""

    return ConteudoGerado(
        titulo_seo=f"{prod_a.nome}: os 3 problemas reais antes de comprar",
        meta_description=(
            f"Analisamos as avaliações de 1 a 4 estrelas do {prod_a.nome}. "
            "Veja problemas de compatibilidade, para quem serve e qual alternativa escolher."
        ),
        artigo_markdown=artigo,
        roteiro_curto=RoteiroCurto(
            gancho_3s=f"Antes de comprar o {prod_a.nome}, olha o que descobri nas notas de 1 a 3 estrelas.",
            dor_principal=dossie.queixas_agrupadas[0].resumo_objetivo,
            explicacao_rapida=dossie.queixas_agrupadas[0].como_evitar_ou_resolver,
            chamada_acao="Deixei o guia completo com a alternativa compatível no link da bio.",
        ),
        post_instagram=PostInstagram(
            slides=[
                f"Vai comprar {prod_a.nome}? Leia isso antes.",
                f"Principal ponto de atenção: {dossie.queixas_agrupadas[0].resumo_objetivo}",
                f"Como evitar dor de cabeça: {dossie.queixas_agrupadas[0].como_evitar_ou_resolver}",
                f"Para quem serve: {dossie.para_quem_serve[0] if dossie.para_quem_serve else 'Uso compatível com o manual'}",
                f"Evite se: {dossie.para_quem_nao_serve[0] if dossie.para_quem_nao_serve else 'Não atender aos requisitos'}",
                "Link seguro e comparativo completo na bio.",
            ],
            legenda=(
                f"Antes de fechar o carrinho no {prod_a.nome}, confira o que quem já comprou relatou "
                f"nas avaliações de 1 a 4 estrelas.\n\n"
                f"Resumo direto: {dossie.veredito_geral}\n\n"
                "Comente \"QUERO\" para receber o guia e o link seguro no Direct, ou acesse direto na bio (raioxdacompra.online)."
            ),
            hashtags=["#casainteligente", "#reviewreal", "#comprasinteligentes", "#shopee"],
        ),
    )


def executar_redator(
    entrada: EntradaNormalizada,
    dossie: DossieAnalise,
    llm: LLMClient,
) -> ConteudoGerado:
    """Gera o artigo SEO completo e o roteiro curto derivado."""
    if llm.mock:
        return _mock_conteudo(entrada, dossie)

    payload = {
        "palavra_chave_seo": entrada.palavra_chave_seo,
        "produto_principal": entrada.produto_principal.nome,
        "plataforma_principal": entrada.produto_principal.plataforma_principal,
        "url_afiliado_principal": entrada.url_afiliado_principal,
        "alternativa_recomendada": (
            entrada.alternativa_recomendada.nome if entrada.alternativa_recomendada else None
        ),
        "url_afiliado_alternativa": entrada.url_afiliado_alternativa,
        "dossie": dossie.model_dump(),
    }
    user_prompt = (
        "Escreva o artigo SEO e o roteiro curto com base no dossiê abaixo:\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )
    return llm.generate_structured(SYSTEM_PROMPT, user_prompt, ConteudoGerado)
