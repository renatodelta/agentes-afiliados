"""Gerador de cards visuais (1080x1350 PNG) para carrosséis do Instagram."""

from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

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
    titulo = "Raio-X da Compra"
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


def _apply_gradient_scrim(
    img: Image.Image,
    dark_mode: bool,
    top_area: bool = False,
) -> Image.Image:
    """Aplica um gradiente suave para garantir contraste do texto sobre ilustrações."""
    overlay = Image.new("RGBA", (CARD_WIDTH, CARD_HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    base_rgb = (15, 23, 42) if dark_mode else (248, 250, 252)

    for y in range(CARD_HEIGHT):
        ratio = y / CARD_HEIGHT
        if top_area:
            # Mais opaco na metade superior onde fica o texto
            alpha = int(230 * max(0.0, min(1.0, 1.15 - ratio * 1.35)))
        else:
            # Mais opaco na metade inferior onde fica o texto da capa/CTA
            alpha = int(235 * max(0.0, min(1.0, (ratio - 0.25) * 1.45)))
        draw.line([(0, y), (CARD_WIDTH, y)], fill=(*base_rgb, alpha))

    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def _render_slide(
    texto: str,
    indice: int,
    total: int,
    nicho: str,
    destino: Path,
    bg_image_path: Path | None = None,
) -> Path:
    is_cover_or_cta = indice == 1 or indice == total
    is_dark = is_cover_or_cta or indice == 5
    bg_color = (15, 23, 42) if is_dark else (248, 250, 252)
    fg_color = (255, 255, 255) if is_dark else (15, 23, 42)
    muted_color = (226, 232, 240) if is_dark else (71, 85, 105)
    accent_color = (238, 77, 45)
    badge_bg = (30, 41, 59) if is_dark else (255, 242, 238)

    if bg_image_path and bg_image_path.exists():
        with Image.open(bg_image_path) as bg:
            img = ImageOps.fit(bg.convert("RGB"), (CARD_WIDTH, CARD_HEIGHT), method=Image.Resampling.LANCZOS)
        img = _apply_gradient_scrim(img, dark_mode=is_dark, top_area=not is_cover_or_cta)
    else:
        img = Image.new("RGB", (CARD_WIDTH, CARD_HEIGHT), color=bg_color)

    draw = ImageDraw.Draw(img)

    # Barra superior laranja Shopee
    draw.rectangle([(0, 0), (CARD_WIDTH, 16)], fill=accent_color)

    font_badge = _load_font(28, bold=True)
    font_main = _load_font(56 if is_cover_or_cta else 48, bold=True)
    font_footer = _load_font(28, bold=False)

    margin_x = 88
    # Badge de nicho e contagem de slides
    badge_text = f"{nicho.upper()}  ·  {indice}/{total}"
    draw.rounded_rectangle([(margin_x, 76), (margin_x + 560, 136)], radius=24, fill=badge_bg)
    draw.text((margin_x + 24, 88), badge_text[:34], font=font_badge, fill=accent_color)

    # Texto principal posicionado na área livre da ilustração
    linhas = textwrap.wrap(texto.strip(), width=25)
    line_height = 72 if is_cover_or_cta else 64
    if bg_image_path and bg_image_path.exists():
        y = 770 if is_cover_or_cta else 210
    else:
        total_text_height = len(linhas) * line_height
        y = max(250, (CARD_HEIGHT - total_text_height) // 2 - 40)

    for linha in linhas:
        draw.text((margin_x, y), linha, font=font_main, fill=fg_color)
        y += line_height

    # Rodapé fixo do card
    draw.line(
        [(margin_x, CARD_HEIGHT - 135), (CARD_WIDTH - margin_x, CARD_HEIGHT - 135)],
        fill=(71, 85, 105) if is_dark else (203, 213, 225),
        width=2,
    )
    footer_msg = (
        "Deslize para o lado  →"
        if indice < total
        else "Link seguro e análise completa na bio"
    )
    draw.text((margin_x, CARD_HEIGHT - 100), footer_msg, font=font_footer, fill=muted_color)
    draw.text(
        (CARD_WIDTH - margin_x, CARD_HEIGHT - 100),
        "@raioxdacompra.online",
        font=font_badge,
        fill=accent_color,
        anchor="ra",
    )

    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino, format="PNG", optimize=True)
    return destino


def gerar_cards_instagram(
    slides: list[str],
    slug: str,
    output_root: Path,
    nicho: str = "Casa Inteligente",
    background_images: dict[int, Path] | None = None,
) -> list[Path]:
    """Gera imagens PNG 1080x1350 para todos os slides em `output_root/<slug>/`."""
    if not slides:
        return []

    pasta = output_root / slug
    gerados: list[Path] = []
    total = len(slides)
    bg_map = background_images or {}
    for idx, texto in enumerate(slides, start=1):
        destino = pasta / f"slide_{idx}.png"
        gerados.append(
            _render_slide(
                texto=texto,
                indice=idx,
                total=total,
                nicho=nicho,
                destino=destino,
                bg_image_path=bg_map.get(idx),
            )
        )
    return gerados
