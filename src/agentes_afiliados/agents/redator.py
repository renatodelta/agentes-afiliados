"""Agente 03: Redator (gera artigo SEO anti-arrependimento + roteiro curto)."""

from __future__ import annotations

import json

from ..llm_client import LLMClient
from ..schemas import ConteudoGerado, DossieAnalise, EntradaNormalizada, RoteiroCurto

SYSTEM_PROMPT = """Você é um redator técnico focado em SEO de intenção de compra (guia anti-arrependimento).
Regras obrigatórias:
1. Tom direto, prático e honesto — zero clichês de IA ("no mundo atual", "revolucionário", "vale cada centavo").
2. NUNCA coloque preços estáticos (ex.: "R$ 199,00") no texto. Use faixas relativas ou diga "confira o preço atualizado".
3. Sempre inclua os links de afiliado exatamente com as tags HTML:
   <a href="URL" target="_blank" rel="sponsored noopener noreferrer">TEXTO</a>
4. Estruture o artigo com: Veredito Rápido, Tabela de Dores Reais, Para Quem Serve / Não Serve, Alternativa Recomendada (Produto B) e FAQ baseado em dúvidas reais.
5. Gere também um roteiro curto (30-45s) para Reels/TikTok/Shorts com o mesmo dossiê."""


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
    if prod_b is not None:
        bloco_alt = (
            f"## Alternativa que resolve os principais gargalos: {prod_b.nome}\n\n"
            f"{dossie.motivo_alternativa_b}\n\n"
            f'<a href="{url_b}" target="_blank" rel="sponsored noopener noreferrer">'
            f"Conferir {prod_b.nome} na {prod_b.plataforma_principal.capitalize()}</a>\n"
        )

    artigo = f"""# {prod_a.nome}: Vale a pena? Análise das reclamações reais

**Palavra-chave foco:** `{entrada.palavra_chave_seo}`

## Veredito Rápido
{dossie.veredito_geral}

<a href="{url_a}" target="_blank" rel="sponsored noopener noreferrer">Ver preço atualizado e especificações do {prod_a.nome}</a>

## Principais reclamações reais (1 a 4 estrelas)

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
---
*Nota de transparência: os links acima são de afiliado. Se você comprar por eles, podemos receber uma comissão sem custo extra para você.*
"""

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
