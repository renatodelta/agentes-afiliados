"""Agente 04: Revisor de Qualidade e Compliance (regras Amazon/Shopee e anti-clichê)."""

from __future__ import annotations

import re

from ..schemas import ConteudoGerado, RelatorioRevisao

CLICHES_IA = [
    "no mundo atual",
    "nos dias de hoje",
    "revolucionário",
    "divisor de águas",
    "vale cada centavo",
    "sem sombra de dúvidas",
    "em suma",
    "anti-arrependimento",
    "anti arrependimento",
]

PADRAO_PRECO_ESTATICO = re.compile(r"R\$\s*\d+(?:[.,]\d{1,2})?", re.IGNORECASE)
PADRAO_LINK_HTML = re.compile(r"<a\s+([^>]+)>", re.IGNORECASE)


def executar_revisor(conteudo: ConteudoGerado) -> RelatorioRevisao:
    """Valida regras obrigatórias de compliance e limpa clichês conhecidos."""
    texto = conteudo.artigo_markdown
    alertas: list[str] = []
    cliches_removidos: list[str] = []

    # 1. Detectar preços estáticos (proibido nas diretrizes Amazon)
    precos_encontrados = PADRAO_PRECO_ESTATICO.findall(texto)
    if precos_encontrados:
        alertas.append(
            f"Preço estático detectado no artigo ({', '.join(precos_encontrados)}). "
            "Remova valores fixos para cumprir regras da Amazon."
        )

    # 2. Validar atributos obrigatórios nos links HTML
    links = PADRAO_LINK_HTML.findall(texto)
    if not links:
        alertas.append("Nenhum link HTML de afiliado encontrado no artigo.")
    for attrs in links:
        attrs_lower = attrs.lower()
        if 'target="_blank"' not in attrs_lower:
            alertas.append(f"Link sem target=\"_blank\": <a {attrs}>")
        if "sponsored" not in attrs_lower or "noopener" not in attrs_lower:
            alertas.append(
                f"Link sem rel=\"sponsored noopener noreferrer\": <a {attrs}>"
            )

    # 3. Sinalizar e limpar clichês óbvios de IA
    for cliche in CLICHES_IA:
        padrao = re.compile(re.escape(cliche), re.IGNORECASE)
        if padrao.search(texto):
            cliches_removidos.append(cliche)
            texto = padrao.sub("", texto)

    aprovado = len(alertas) == 0
    return RelatorioRevisao(
        aprovado=aprovado,
        alertas=alertas,
        cliches_removidos=cliches_removidos,
        artigo_final_markdown=texto.strip() + "\n",
    )
