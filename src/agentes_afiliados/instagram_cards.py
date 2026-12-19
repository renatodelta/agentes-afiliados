"""Gerador de cards visuais (1080x1350 PNG) para carrosséis do Instagram."""

from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CARD_WIDTH = 1080
CARD_HEIGHT = 1350

_BOLD_FONT_CANDIDATES = (
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
)
_REGULAR_FONT_CANDIDATES = (
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
)


@dataclass(frozen=True)
class InstagramMarkdownData:
    """Dados extraídos de um arquivo `*_instagram.md`."""

    titulo: str
    slides: list[str]
    legenda: str


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = _BOLD_FONT_CANDIDATES if bold else _REGULAR_FONT_CANDIDATES
    for candidate in candidates:
        path = Path(candidate)
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def parse_instagram_markdown(md_text: str) -> InstagramMarkdownData:
    """Extrai título, slides e legenda de `03_instagram.md` ou `<slug>_instagram.md`."""
    titulo = "Guia Anti-Arrependimento"
    m_title = re.search(r"^#\s+Post Instagram\s+—\s+(.+)$", md_text, re.MULTILINE)
    if m_title:
        titulo = m_title.group(1).strip()

    slides = [
        m.group(1).strip()
        for m in re.finditer(r"###\s+Slide\s+\d+\s*\n+([^\n#]+)", md_text)
    ]

    legenda = ""
    m_leg = re.search(r"##\s+Legenda\s*\n+([\s\S]+)$", md_text)
    if m_leg:
        legenda = m_leg.group(1).strip()

    return InstagramMarkdownData(titulo=titulo, slides=slides, legenda=legenda)


def _render_slide(
    texto: str,
    indice: int,
    total: int,
    nicho: str,
    destino: Path,
) -> Path:
    is_cover_or_cta = indice == 1 or indice == total
    bg_color = (15, 23, 42) if is_cover_or_cta else (248, 250, 252)
    fg_color = (255, 255, 255) if is_cover_or_cta else (15, 23, 42)
    muted_color = (203, 213, 225) if is_cover_or_cta else (100, 116, 139)
    accent_color = (238, 77, 45)
    badge_bg = (255, 242, 238) if not is_cover_or_cta else (30, 41, 59)

    img = Image.new("RGB", (CARD_WIDTH, CARD_HEIGHT), color=bg_color)
    draw = ImageDraw.Draw(img)

    # Barra superior laranja Shopee
    draw.rectangle([(0, 0), (CARD_WIDTH, 16)], fill=accent_color)

    font_badge = _load_font(28, bold=True)
    font_main = _load_font(58 if is_cover_or_cta else 52, bold=True)
    font_footer = _load_font(28, bold=False)

    margin_x = 96
    # Badge de nicho e contagem de slides
    badge_text = f"{nicho.upper()}  ·  {indice}/{total}"
    draw.rounded_rectangle([(margin_x, 86), (margin_x + 560, 146)], radius=24, fill=badge_bg)
    draw.text((margin_x + 24, 98), badge_text[:34], font=font_badge, fill=accent_color)

    # Texto principal centralizado verticalmente com quebra de linha segura
    linhas = textwrap.wrap(texto.strip(), width=24)
    line_height = 76 if is_cover_or_cta else 70
    total_text_height = len(linhas) * line_height
    y = max(250, (CARD_HEIGHT - total_text_height) // 2 - 40)

    for linha in linhas:
        draw.text((margin_x, y), linha, font=font_main, fill=fg_color)
        y += line_height

    # Rodapé fixo do card
    draw.line([(margin_x, CARD_HEIGHT - 150), (CARD_WIDTH - margin_x, CARD_HEIGHT - 150)], fill=(51, 65, 85) if is_cover_or_cta else (226, 232, 240), width=2)
    footer_msg = (
        "Deslize para o lado  →"
        if indice < total
        else "Link seguro e análise completa na bio"
    )
    draw.text((margin_x, CARD_HEIGHT - 115), footer_msg, font=font_footer, fill=muted_color)
    draw.text((CARD_WIDTH - margin_x - 280, CARD_HEIGHT - 115), "Guias Shopee", font=font_badge, fill=accent_color)

    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino, format="PNG", optimize=True)
    return destino


def gerar_cards_instagram(
    slides: list[str],
    slug: str,
    output_root: Path,
    nicho: str = "Casa Inteligente",
) -> list[Path]:
    """Gera imagens PNG 1080x1350 para todos os slides em `output_root/<slug>/`."""
    if not slides:
        return []

    pasta = output_root / slug
    gerados: list[Path] = []
    total = len(slides)
    for idx, texto in enumerate(slides, start=1):
        destino = pasta / f"slide_{idx}.png"
        gerados.append(_render_slide(texto=texto, indice=idx, total=total, nicho=nicho, destino=destino))
    return gerados
