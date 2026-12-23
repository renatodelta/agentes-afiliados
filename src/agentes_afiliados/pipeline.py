"""Orquestrador principal do pipeline dos 4 agentes."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .agents.analista import executar_analista
from .agents.coletor import executar_coletor
from .agents.redator import executar_redator
from .agents.revisor import executar_revisor
from .config import Settings, get_settings
from .llm_client import LLMClient
from .schemas import LoteEntrada, RelatorioRevisao


def run_pipeline(
    input_path: Path,
    mock: bool = False,
    settings: Settings | None = None,
) -> tuple[Path, RelatorioRevisao]:
    """Executa os 4 agentes em sequência e grava os artefatos em output/<slug>/."""
    cfg = settings or get_settings()
    raw_data = json.loads(input_path.read_text(encoding="utf-8"))
    lote = LoteEntrada.model_validate(raw_data)

    llm = LLMClient(settings=cfg, mock=mock)

    # 01 - Coletor / Normalizador
    normalizado = executar_coletor(lote, cfg)

    # 02 - Analista de Reclamações
    dossie = executar_analista(normalizado, llm)

    # 03 - Redator (Artigo SEO + Roteiro Curto)
    conteudo = executar_redator(normalizado, dossie, llm)

    # 04 - Revisor (Qualidade & Compliance)
    revisao = executar_revisor(conteudo)

    out_dir = cfg.output_dir / lote.slug
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "01_normalizado.json").write_text(
        normalizado.model_dump_json(indent=2), encoding="utf-8"
    )
    (out_dir / "02_dossie.json").write_text(
        dossie.model_dump_json(indent=2), encoding="utf-8"
    )
    (out_dir / "03_artigo.md").write_text(
        revisao.artigo_final_markdown, encoding="utf-8"
    )
    (out_dir / "03_roteiro.md").write_text(
        (
            f"# Roteiro Curto — {conteudo.titulo_seo}\n\n"
            f"- **Gancho (0-3s):** {conteudo.roteiro_curto.gancho_3s}\n"
            f"- **Dor principal:** {conteudo.roteiro_curto.dor_principal}\n"
            f"- **Explicação rápida:** {conteudo.roteiro_curto.explicacao_rapida}\n"
            f"- **CTA:** {conteudo.roteiro_curto.chamada_acao}\n"
        ),
        encoding="utf-8",
    )
    if conteudo.post_instagram is not None:
        slides_md = "\n".join(
            f"### Slide {i}\n{texto}\n"
            for i, texto in enumerate(conteudo.post_instagram.slides, start=1)
        )
        legenda_limpa = conteudo.post_instagram.legenda.strip()
        hashtags_norm = [
            tag if tag.startswith("#") else f"#{tag}"
            for tag in (t.strip() for t in conteudo.post_instagram.hashtags)
            if tag
        ]
        hashtags_faltantes = [
            tag for tag in hashtags_norm if tag.lower() not in legenda_limpa.lower()
        ]
        bloco_hashtags = f"\n\n{' '.join(hashtags_faltantes)}" if hashtags_faltantes else ""
        (out_dir / "03_instagram.md").write_text(
            (
                f"# Post Instagram — {conteudo.titulo_seo}\n\n"
                f"## Carrossel\n\n{slides_md}\n"
                f"## Legenda\n\n{legenda_limpa}{bloco_hashtags}\n"
            ),
            encoding="utf-8",
        )
    (out_dir / "04_revisao.json").write_text(
        revisao.model_dump_json(indent=2), encoding="utf-8"
    )

    return out_dir, revisao


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Executa o pipeline de agentes afiliados."
    )
    parser.add_argument(
        "--input",
        required=True,
        type=Path,
        help="Caminho para o JSON de entrada do lote de produtos.",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Executa em modo demonstração offline sem chamar API de LLM.",
    )
    args = parser.parse_args()

    out_dir, revisao = run_pipeline(input_path=args.input, mock=args.mock)
    status = "APROVADO" if revisao.aprovado else "COM ALERTAS"
    print(f"Pipeline concluído ({status}). Arquivos gerados em: {out_dir}")
    if revisao.alertas:
        for alerta in revisao.alertas:
            print(f" - [ALERTA] {alerta}")


if __name__ == "__main__":
    main()
