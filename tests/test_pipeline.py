"""Testes unitários e de integração offline do pipeline."""

from __future__ import annotations

from pathlib import Path

from agentes_afiliados.agents.coletor import build_affiliate_url
from agentes_afiliados.agents.revisor import executar_revisor
from agentes_afiliados.config import Settings
from agentes_afiliados.pipeline import run_pipeline
from agentes_afiliados.schemas import ConteudoGerado, RoteiroCurto


def test_build_affiliate_url_amazon_e_shopee() -> None:
    cfg = Settings(
        amazon_affiliate_tag="minha-tag-20",
        shopee_affiliate_params="utm_source=teste&utm_medium=afiliado",
    )
    amz = build_affiliate_url("https://www.amazon.com.br/dp/B001", "amazon", cfg)
    shp = build_affiliate_url("https://shopee.com.br/item-1", "shopee", cfg)
    shp_short = build_affiliate_url("https://s.shopee.com.br/9fNLcbHsI5", "shopee", cfg)

    assert "tag=minha-tag-20" in amz
    assert "utm_source=teste" in shp
    assert "utm_medium=afiliado" in shp
    assert shp_short == "https://s.shopee.com.br/9fNLcbHsI5"


def test_revisor_detecta_preco_estatico_e_link_invalido() -> None:
    conteudo = ConteudoGerado(
        titulo_seo="Teste",
        meta_description="Teste",
        artigo_markdown=(
            "No mundo atual custa R$ 149,90 e tem "
            '<a href="https://amazon.com.br/dp/X">link</a>.'
        ),
        roteiro_curto=RoteiroCurto(
            gancho_3s="g",
            dor_principal="d",
            explicacao_rapida="e",
            chamada_acao="c",
        ),
    )
    relatorio = executar_revisor(conteudo)
    assert not relatorio.aprovado
    assert any("Preço estático" in a for a in relatorio.alertas)
    assert any("target=" in a for a in relatorio.alertas)
    assert "no mundo atual" in [c.lower() for c in relatorio.cliches_removidos]


def test_pipeline_mock_completo(tmp_path: Path) -> None:
    cfg = Settings(
        amazon_affiliate_tag="teste-20",
        shopee_affiliate_params="utm_source=blog",
        output_dir=tmp_path,
    )
    exemplo = Path("data/exemplos/casa_inteligente_interruptor.json")
    out_dir, revisao = run_pipeline(input_path=exemplo, mock=True, settings=cfg)

    assert revisao.aprovado
    assert (out_dir / "01_normalizado.json").exists()
    assert (out_dir / "02_dossie.json").exists()
    assert (out_dir / "03_artigo.md").exists()
    assert (out_dir / "03_roteiro.md").exists()
    assert (out_dir / "04_revisao.json").exists()

    artigo = (out_dir / "03_artigo.md").read_text(encoding="utf-8")
    assert "tag=teste-20" in artigo
    assert 'rel="sponsored noopener noreferrer"' in artigo
