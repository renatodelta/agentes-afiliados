"""Exportador de artigos aprovados para formato de Blog Estático (Markdown + Frontmatter)."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from .config import Settings
from .instagram_cards import gerar_cards_instagram, parse_instagram_markdown


def _extrair_titulo(artigo_md: str, fallback: str) -> str:
    """Extrai o primeiro H1 do Markdown como título do frontmatter."""
    for linha in artigo_md.splitlines():
        m = re.match(r"^#\s+(.+)$", linha.strip())
        if m:
            return m.group(1).strip()
    return fallback


def _yaml_escape(valor: str) -> str:
    """Escapa aspas duplas para valores YAML em uma única linha."""
    return valor.replace('"', '\\"').strip()


def exportar_para_blog(
    pipeline_out_dir: Path,
    settings: Settings,
    export_dir: Path | None = None,
) -> tuple[Path, Path]:
    """Gera arquivo `<slug>.md` com frontmatter YAML e `<slug>_roteiro.md` na pasta do blog."""
    destino = export_dir or settings.blog_export_dir
    destino.mkdir(parents=True, exist_ok=True)

    normalizado = json.loads((pipeline_out_dir / "01_normalizado.json").read_text(encoding="utf-8"))
    artigo_md = (pipeline_out_dir / "03_artigo.md").read_text(encoding="utf-8")
    roteiro_md = (pipeline_out_dir / "03_roteiro.md").read_text(encoding="utf-8")

    slug = normalizado.get("slug", pipeline_out_dir.name)
    nicho = normalizado.get("nicho", "Geral")
    keyword = normalizado.get("palavra_chave_seo", "")
    titulo = _extrair_titulo(artigo_md, fallback=slug.replace("-", " ").title())
    hoje = date.today().isoformat()

    frontmatter = "\n".join(
        [
            "---",
            f'title: "{_yaml_escape(titulo)}"',
            f'slug: "{_yaml_escape(slug)}"',
            f'nicho: "{_yaml_escape(nicho)}"',
            f'keyword: "{_yaml_escape(keyword)}"',
            f'date: "{hoje}"',
            "affiliate_disclosure: true",
            "---",
            "",
        ]
    )

    artigo_destino = destino / f"{slug}.md"
    roteiro_destino = destino / f"{slug}_roteiro.md"
    artigo_destino.write_text(frontmatter + artigo_md, encoding="utf-8")
    roteiro_destino.write_text(roteiro_md, encoding="utf-8")

    instagram_src = pipeline_out_dir / "03_instagram.md"
    if instagram_src.exists():
        ig_text = instagram_src.read_text(encoding="utf-8")
        (destino / f"{slug}_instagram.md").write_text(ig_text, encoding="utf-8")
        ig_data = parse_instagram_markdown(ig_text)
        if ig_data.slides:
            gerar_cards_instagram(
                slides=ig_data.slides,
                slug=slug,
                output_root=settings.social_assets_dir,
                nicho=nicho,
            )

    return artigo_destino, roteiro_destino
