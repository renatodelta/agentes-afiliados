"""Schemas Pydantic que definem os contratos entre os 4 agentes."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


Plataforma = Literal["amazon", "shopee"]


class AvaliacaoBruta(BaseModel):
    """Avaliação coletada de um produto (entrada semi-automática ou API)."""

    estrelas: int = Field(ge=1, le=5)
    titulo: str = ""
    resumo_dor: str = Field(
        min_length=3,
        description="Síntese da avaliação sem copiar texto literal de terceiros.",
    )
    compra_verificada: bool = True


class ProdutoEntrada(BaseModel):
    """Dados de entrada de um produto candidato."""

    id: str
    nome: str
    marca: str
    categoria: str
    plataforma_principal: Plataforma
    url_base: str
    especificacoes_chave: list[str] = Field(default_factory=list)
    avaliacoes: list[AvaliacaoBruta] = Field(default_factory=list)


class LoteEntrada(BaseModel):
    """Par de análise: Produto A (principal) e Alternativa B (opcional)."""

    slug: str
    nicho: str = "Casa Inteligente e Automação"
    palavra_chave_seo: str
    produto_principal: ProdutoEntrada
    alternativa_recomendada: ProdutoEntrada | None = None


class EntradaNormalizada(BaseModel):
    """Saída do Agente 01 (Coletor/Normalizador)."""

    slug: str
    nicho: str
    palavra_chave_seo: str
    produto_principal: ProdutoEntrada
    alternativa_recomendada: ProdutoEntrada | None = None
    distribuicao_estrelas_principal: dict[int, int]
    amostra_critica_principal: list[AvaliacaoBruta]
    url_afiliado_principal: str
    url_afiliado_alternativa: str | None = None


class CategoriaQueixa(BaseModel):
    """Agrupamento de reclamações reais identificadas nas avaliações."""

    categoria: str = Field(
        description="Ex.: Compatibilidade Elétrica, Conexão Wi-Fi, Instalação Física, App."
    )
    frequencia_estimada: Literal["alta", "media", "baixa"]
    tipo_problema: Literal["defeito_real", "erro_de_uso", "limitacao_projeto"]
    resumo_objetivo: str
    como_evitar_ou_resolver: str


class DossieAnalise(BaseModel):
    """Saída do Agente 02 (Analista de Reclamações)."""

    produto_nome: str
    veredito_geral: str
    queixas_agrupadas: list[CategoriaQueixa]
    para_quem_serve: list[str]
    para_quem_nao_serve: list[str]
    motivo_alternativa_b: str
    duvidas_frequentes_reais: list[str]


class RoteiroCurto(BaseModel):
    """Roteiro derivado para Reels / TikTok / YouTube Shorts."""

    gancho_3s: str
    dor_principal: str
    explicacao_rapida: str
    chamada_acao: str


class PostInstagram(BaseModel):
    """Carrossel e legenda prontos para publicação no Instagram."""

    slides: list[str] = Field(
        description="5 a 7 textos curtos e diretos, um por slide do carrossel."
    )
    legenda: str
    hashtags: list[str] = Field(default_factory=list)


class ConteudoGerado(BaseModel):
    """Saída do Agente 03 (Redator)."""

    titulo_seo: str
    meta_description: str
    artigo_markdown: str
    roteiro_curto: RoteiroCurto
    post_instagram: PostInstagram | None = None


class RelatorioRevisao(BaseModel):
    """Saída do Agente 04 (Revisor de Qualidade & Compliance)."""

    aprovado: bool
    alertas: list[str] = Field(default_factory=list)
    cliches_removidos: list[str] = Field(default_factory=list)
    artigo_final_markdown: str
