"""Gerador de cards visuais (1080x1350 PNG) para carrosséis do Instagram."""

from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

CARD_WIDTH = 1080
CARD_HEIGHT = 1350

ASSETS_BG_DIR = Path(__file__).resolve().parent / "assets" / "instagram_bg"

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


def _default_backgrounds(total: int) -> dict[int, Path]:
    """Mapeia os fundos padrão (capa, alertas e solução) incluídos no projeto."""
    cover = ASSETS_BG_DIR / "cover.jpg"
    alert = ASSETS_BG_DIR / "alert.jpg"
    solution = ASSETS_BG_DIR / "solution.jpg"
    bgs: dict[int, Path] = {}
    for idx in range(1, total + 1):
        if idx == 1 or idx == total:
            if cover.exists():
                bgs[idx] = cover
        elif total >= 4 and idx == total - 1 and solution.exists():
            bgs[idx] = solution
        elif alert.exists():
            bgs[idx] = alert
    return bgs


def _split_heading_and_body(texto: str) -> tuple[str, str]:
    """Separa prefixo de destaque (ex. 'Erro 1:') do corpo principal do slide."""
    limpo = texto.strip()
    if ":" in limpo:
        head, rest = limpo.split(":", 1)
        if 3 <= len(head.strip()) <= 32 and rest.strip():
            return f"{head.strip()}:", rest.strip()
    return "", limpo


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
            alpha = int(235 * max(0.0, min(1.0, 1.18 - ratio * 1.38)))
        else:
            alpha = int(240 * max(0.0, min(1.0, (ratio - 0.22) * 1.48)))
        draw.line([(0, y), (CARD_WIDTH, y)], fill=(*base_rgb, alpha))

    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def _draw_progress_dots(
    draw: ImageDraw.Draw,
    indice: int,
    total: int,
    accent_color: tuple[int, int, int],
    inactive_color: tuple[int, int, int],
    right_x: int,
    center_y: int,
) -> None:
    """Desenha indicadores de progresso do carrossel no topo direito."""
    dot_r = 7
    gap = 22
    start_x = right_x - (total - 1) * gap
    for i in range(1, total + 1):
        cx = start_x + (i - 1) * gap
        color = accent_color if i == indice else inactive_color
        r = dot_r + 2 if i == indice else dot_r
        draw.ellipse([(cx - r, center_y - r), (cx + r, center_y + r)], fill=color)


def _render_slide(
    texto: str,
    indice: int,
    total: int,
    nicho: str,
    destino: Path,
    bg_image_path: Path | None = None,
) -> Path:
    is_cover_or_cta = indice == 1 or indice == total
    is_solution = total >= 4 and indice == total - 1
    is_dark = is_cover_or_cta or is_solution
    bg_color = (15, 23, 42) if is_dark else (248, 250, 252)
    fg_color = (255, 255, 255) if is_dark else (15, 23, 42)
    muted_color = (226, 232, 240) if is_dark else (71, 85, 105)
    accent_color = (16, 185, 129) if is_solution else (238, 77, 45)
    highlight_color = (
        (52, 211, 153)
        if is_solution
        else ((251, 146, 60) if is_dark else (238, 77, 45))
    )
    badge_bg = (30, 41, 59) if is_dark else (255, 242, 238)

    if bg_image_path and bg_image_path.exists():
        with Image.open(bg_image_path) as bg:
            img = ImageOps.fit(
                bg.convert("RGB"),
                (CARD_WIDTH, CARD_HEIGHT),
                method=Image.Resampling.LANCZOS,
            )
        img = _apply_gradient_scrim(img, dark_mode=is_dark, top_area=not is_cover_or_cta)
    else:
        img = Image.new("RGB", (CARD_WIDTH, CARD_HEIGHT), color=bg_color)

    draw = ImageDraw.Draw(img)

    # Barra superior laranja Shopee
    draw.rectangle([(0, 0), (CARD_WIDTH, 16)], fill=accent_color)

    font_badge = _load_font(26, bold=True)
    font_head = _load_font(44, bold=True)
    font_main = _load_font(56 if is_cover_or_cta else 48, bold=True)
    font_footer = _load_font(27, bold=False)

    margin_x = 84
    # Badge de nicho e contagem de slides + bolinhas de progresso
    badge_text = f"{nicho.upper()}  ·  {indice}/{total}"
    draw.rounded_rectangle([(margin_x, 74), (margin_x + 540, 132)], radius=24, fill=badge_bg)
    draw.text((margin_x + 22, 87), badge_text[:34], font=font_badge, fill=highlight_color)
    _draw_progress_dots(
        draw,
        indice=indice,
        total=total,
        accent_color=accent_color,
        inactive_color=(71, 85, 105) if is_dark else (203, 213, 225),
        right_x=CARD_WIDTH - margin_x,
        center_y=103,
    )

    heading, body = _split_heading_and_body(texto)
    linhas_body = textwrap.wrap(body, width=25)
    line_height = 70 if is_cover_or_cta else 62

    if bg_image_path and bg_image_path.exists():
        y = 740 if is_cover_or_cta else 200
    else:
        total_text_height = len(linhas_body) * line_height + (64 if heading else 0)
        y = max(240, (CARD_HEIGHT - total_text_height) // 2 - 40)

    if heading:
        draw.text((margin_x, y), heading, font=font_head, fill=highlight_color)
        y += 62

    for linha in linhas_body:
        draw.text((margin_x, y), linha, font=font_main, fill=fg_color)
        y += line_height

    # Botão CTA visual no último slide
    if indice == total:
        btn_y = min(y + 34, CARD_HEIGHT - 240)
        draw.rounded_rectangle(
            [(margin_x, btn_y), (margin_x + 480, btn_y + 74)],
            radius=18,
            fill=accent_color,
        )
        draw.text(
            (margin_x + 32, btn_y + 20),
            "Comente QUERO  →",
            font=font_badge,
            fill=(255, 255, 255),
        )

    # Rodapé fixo do card
    draw.line(
        [(margin_x, CARD_HEIGHT - 135), (CARD_WIDTH - margin_x, CARD_HEIGHT - 135)],
        fill=(71, 85, 105) if is_dark else (203, 213, 225),
        width=2,
    )
    footer_msg = (
        "Deslize para o lado  →"
        if indice < total
        else "Ou acesse na bio: raioxdacompra.online"
    )
    draw.text((margin_x, CARD_HEIGHT - 100), footer_msg, font=font_footer, fill=muted_color)
    draw.text(
        (CARD_WIDTH - margin_x, CARD_HEIGHT - 100),
        "@raioxdacompra.online",
        font=font_badge,
        fill=highlight_color,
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
    bg_map = background_images if background_images is not None else _default_backgrounds(total)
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
