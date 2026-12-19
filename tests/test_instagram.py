"""Testes do gerador de cards PNG e do publicador Instagram Graph API."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from agentes_afiliados.config import Settings
from agentes_afiliados.instagram_cards import (
    CARD_HEIGHT,
    CARD_WIDTH,
    gerar_cards_instagram,
    parse_instagram_markdown,
)
from agentes_afiliados.instagram_publisher import InstagramPublisher


def test_parse_e_gerar_cards_instagram(tmp_path: Path) -> None:
    md = (
        "# Post Instagram — Produto Teste\n\n"
        "## Carrossel\n\n"
        "### Slide 1\n"
        "Alerta antes de comprar!\n\n"
        "### Slide 2\n"
        "Erro 1: conferir voltagem.\n\n"
        "### Slide 3\n"
        "Link na bio.\n\n"
        "## Legenda\n\n"
        "Confira o guia completo na bio. #shopee\n"
    )
    parsed = parse_instagram_markdown(md)
    assert parsed.titulo == "Produto Teste"
    assert len(parsed.slides) == 3
    assert "guia completo" in parsed.legenda

    arquivos = gerar_cards_instagram(
        slides=parsed.slides,
        slug="produto-teste",
        output_root=tmp_path,
        nicho="Casa Inteligente",
    )
    assert len(arquivos) == 3
    for arq in arquivos:
        assert arq.exists()
        with Image.open(arq) as img:
            assert img.size == (CARD_WIDTH, CARD_HEIGHT)


def test_instagram_publisher_config() -> None:
    assert not InstagramPublisher(Settings()).is_configured
    assert InstagramPublisher(
        Settings(instagram_user_id="123", instagram_access_token="tok")
    ).is_configured
