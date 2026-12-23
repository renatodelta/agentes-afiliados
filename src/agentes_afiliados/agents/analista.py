"""Agente 02: Analista de Reclamações (mineração de dores reais vs. erro de uso)."""

from __future__ import annotations

import json

from ..llm_client import LLMClient
from ..schemas import CategoriaQueixa, DossieAnalise, EntradaNormalizada

SYSTEM_PROMPT = """Você é um analista técnico especialista em Casa Inteligente e e-commerce (Amazon/Shopee).
Sua tarefa é analisar avaliações de 1 a 4 estrelas de um produto e gerar um dossiê técnico objetivo de pré-compra.
Regras obrigatórias:
1. Nunca copie frases literais das avaliações; sintetize os padrões.
2. Separe claramente o que é defeito real do produto, limitação de projeto e erro de instalação/uso do comprador.
3. Identifique para quem o produto serve e para quem NÃO serve.
4. Explique de forma objetiva em que cenário a Alternativa B resolve a principal dor do Produto A."""


def _mock_dossie(entrada: EntradaNormalizada) -> DossieAnalise:
    alt_nome = (
        entrada.alternativa_recomendada.nome
        if entrada.alternativa_recomendada
        else "modelo alternativo compatível"
    )
    return DossieAnalise(
        produto_nome=entrada.produto_principal.nome,
        veredito_geral=(
            "Bom custo-benefício para quem tem fiação com fio neutro na caixa 4x2 e "
            "roteador Wi-Fi 2.4 GHz estável; gera frustração em casas antigas sem neutro "
            "ou com caixas de passagem rasas."
        ),
        queixas_agrupadas=[
            CategoriaQueixa(
                categoria="Compatibilidade Elétrica (Fio Neutro)",
                frequencia_estimada="alta",
                tipo_problema="erro_de_uso",
                resumo_objetivo=(
                    "Parte relevante das notas baixas vem de compradores que tentaram "
                    "instalar sem fio neutro na caixinha ou sem o capacitor quando aplicável."
                ),
                como_evitar_ou_resolver=(
                    "Confirmar antes da compra se existe fio neutro na caixa de parede "
                    "ou optar por modelo específico que dispensa neutro."
                ),
            ),
            CategoriaQueixa(
                categoria="Instalação Física (Caixa 4x2)",
                frequencia_estimada="media",
                tipo_problema="limitacao_projeto",
                resumo_objetivo=(
                    "O módulo traseiro é mais fundo que interruptores mecânicos comuns, "
                    "apertando os fios em caixas antigas e rasas."
                ),
                como_evitar_ou_resolver=(
                    "Verificar profundidade livre mínima de 4,5 cm na caixa 4x2 antes de fechar a compra."
                ),
            ),
            CategoriaQueixa(
                categoria="Estabilidade de Conexão Wi-Fi",
                frequencia_estimada="media",
                tipo_problema="defeito_real",
                resumo_objetivo=(
                    "Relatos de desconexão após quedas de energia ou em redes mistas 2.4/5 GHz."
                ),
                como_evitar_ou_resolver=(
                    "Fixar SSID dedicado em 2.4 GHz ou migrar para versão Zigbee com hub local."
                ),
            ),
        ],
        para_quem_serve=[
            "Quem possui fio neutro disponível no ponto de luz",
            "Quem busca controle por voz via Alexa/Google sem comprar hub extra",
            "Ambientes com bom sinal Wi-Fi 2.4 GHz",
        ],
        para_quem_nao_serve=[
            "Casas antigas sem fio neutro e sem espaço para ajustes",
            "Quem tem muitos dispositivos e sofre com congestionamento no Wi-Fi",
        ],
        motivo_alternativa_b=(
            f"A {alt_nome} resolve exatamente o gargalo de estabilidade e compatibilidade "
            "para quem não quer sobrecarregar o Wi-Fi ou precisa de instalação mais flexível."
        ),
        duvidas_frequentes_reais=[
            "Precisa mesmo de fio neutro para funcionar?",
            "Cabe em caixinha 4x2 padrão brasileiro?",
            "Se a internet cair, o botão físico continua acendendo a luz?",
        ],
    )


def executar_analista(entrada: EntradaNormalizada, llm: LLMClient) -> DossieAnalise:
    """Executa a análise de reclamações sobre a entrada normalizada."""
    if llm.mock:
        return _mock_dossie(entrada)

    payload = {
        "nicho": entrada.nicho,
        "produto_principal": entrada.produto_principal.model_dump(exclude={"avaliacoes"}),
        "distribuicao_estrelas": entrada.distribuicao_estrelas_principal,
        "amostra_critica": [av.model_dump() for av in entrada.amostra_critica_principal],
        "alternativa_recomendada": (
            entrada.alternativa_recomendada.model_dump(exclude={"avaliacoes"})
            if entrada.alternativa_recomendada
            else None
        ),
    }
    user_prompt = (
        "Analise os dados abaixo e produza o dossiê estruturado:\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )
    return llm.generate_structured(SYSTEM_PROMPT, user_prompt, DossieAnalise)
