"""Orquestrador de automação: importação, fila em lote, busca Shopee e exportação."""

from __future__ import annotations

import argparse
import json
import shutil
from dataclasses import dataclass
from pathlib import Path

from .agents.importador import importar_csv_para_fila, importar_texto_para_lote
from .config import Settings, get_settings
from .exporter import exportar_para_blog
from .instagram_cards import gerar_cards_instagram, parse_instagram_markdown
from .instagram_publisher import InstagramPublisher
from .llm_client import LLMClient
from .pipeline import run_pipeline
from .shopee_api import ShopeeAffiliateClient
from .shopee_discovery import enfileirar_melhor_oferta_shopee
from .shopee_feed import importar_feed_shopee_para_fila


@dataclass(frozen=True)
class ResumoFila:
    """Resultado do processamento em lote da fila."""

    total: int
    aprovados: int
    reprovados: int
    arquivos_blog: list[Path]


_TIPOS_PRODUTO: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("cortina", ("cortina", "persiana")),
    ("fechadura", ("fechadura",)),
    ("camera", ("camera", "webcam")),
    ("sensor", ("sensor", "presenca", "movimento")),
    ("lampada", ("lampada", "fita-led", "luminaria")),
    ("tomada", ("tomada", "plug")),
    ("interruptor", ("interruptor", "sonoff")),
    ("aspirador", ("aspirador", "robo")),
    ("controle", ("controle", "infravermelho", "ir")),
    ("campainha", ("campainha", "porteiro")),
)


def _inferir_tipo_produto(nome_ou_slug: str) -> str:
    """Agrupa um slug/título em uma família de produto para evitar repetições seguidas."""
    slug = nome_ou_slug.lower()
    for tipo, palavras in _TIPOS_PRODUTO:
        if any(palavra in slug for palavra in palavras):
            return tipo
    partes = [p for p in slug.split("-") if len(p) >= 3]
    return partes[0] if partes else slug


def _tipos_recentes_publicados(settings: Settings, janela: int = 2) -> list[str]:
    """Retorna os tipos dos últimos guias publicados no blog (mais recente primeiro)."""
    if not settings.blog_export_dir.exists():
        return []
    artigos = [
        p
        for p in settings.blog_export_dir.glob("*.md")
        if not p.stem.endswith(("_roteiro", "_instagram"))
    ]
    artigos.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return [_inferir_tipo_produto(p.stem) for p in artigos[:janela]]


def _selecionar_arquivos_diversos(
    arquivos: list[Path],
    tipos_recentes: list[str],
    limite: int | None,
) -> list[Path]:
    """Seleciona até `limite` itens evitando repetir o tipo dos últimos guias publicados."""
    if limite is None or limite <= 0:
        return arquivos
    restantes = list(arquivos)
    selecionados: list[Path] = []
    recentes = list(tipos_recentes)

    while restantes and len(selecionados) < limite:
        escolhido_idx = 0
        for idx, arq in enumerate(restantes):
            tipo = _inferir_tipo_produto(arq.stem)
            if tipo not in recentes:
                escolhido_idx = idx
                break
        escolhido = restantes.pop(escolhido_idx)
        selecionados.append(escolhido)
        recentes.insert(0, _inferir_tipo_produto(escolhido.stem))
        recentes = recentes[:2]

    return selecionados


def processar_fila(
    mock: bool = False,
    settings: Settings | None = None,
    limite: int | None = None,
) -> ResumoFila:
    """Processa JSONs em `data/fila/` (até `limite`), exporta aprovados e move processados."""
    cfg = settings or get_settings()
    cfg.queue_dir.mkdir(parents=True, exist_ok=True)
    cfg.processed_dir.mkdir(parents=True, exist_ok=True)
    rejeitados_dir = cfg.queue_dir.parent / "rejeitados"
    rejeitados_dir.mkdir(parents=True, exist_ok=True)

    arquivos = sorted(cfg.queue_dir.glob("*.json"))
    tipos_recentes = _tipos_recentes_publicados(cfg, janela=2)
    arquivos = _selecionar_arquivos_diversos(arquivos, tipos_recentes=tipos_recentes, limite=limite)
    aprovados = 0
    reprovados = 0
    arquivos_blog: list[Path] = []

    for arq in arquivos:
        out_dir, revisao = run_pipeline(input_path=arq, mock=mock, settings=cfg)
        if revisao.aprovado:
            aprovados += 1
            artigo_blog, _ = exportar_para_blog(out_dir, settings=cfg)
            arquivos_blog.append(artigo_blog)
            shutil.move(str(arq), str(cfg.processed_dir / arq.name))
        else:
            reprovados += 1
            shutil.move(str(arq), str(rejeitados_dir / arq.name))

    return ResumoFila(
        total=len(arquivos),
        aprovados=aprovados,
        reprovados=reprovados,
        arquivos_blog=arquivos_blog,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Automação em lote do pipeline Agentes Afiliados."
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    p_imp_txt = sub.add_parser("importar-texto", help="Converte arquivo .txt bruto em JSON na fila.")
    p_imp_txt.add_argument("--arquivo", type=Path, required=True, help="Caminho do .txt bruto.")
    p_imp_txt.add_argument("--nicho", default="Casa Inteligente e Automação")
    p_imp_txt.add_argument("--mock", action="store_true")

    p_imp_csv = sub.add_parser("importar-csv", help="Converte CSV de produtos em JSONs na fila.")
    p_imp_csv.add_argument("--arquivo", type=Path, required=True, help="Caminho do CSV.")
    p_imp_csv.add_argument("--mock", action="store_true")

    p_feed = sub.add_parser(
        "importar-feed-shopee",
        help="Filtra o CSV gigante do Feed Shopee em streaming e enfileira os top N.",
    )
    p_feed.add_argument("--arquivo", type=Path, required=True, help="Caminho do CSV do Feed Shopee.")
    p_feed.add_argument(
        "--nichos",
        type=Path,
        default=Path("data/nichos/casa_inteligente.txt"),
        help="Arquivo com termos de busca do nicho.",
    )
    p_feed.add_argument("--top", type=int, default=5, help="Quantidade de produtos para enfileirar.")
    p_feed.add_argument("--nicho", default="Casa Inteligente e Automação")
    p_feed.add_argument("--mock", action="store_true")

    p_fila = sub.add_parser("rodar-fila", help="Processa JSONs em data/fila/.")
    p_fila.add_argument("--mock", action="store_true")
    p_fila.add_argument("--limite", type=int, default=None, help="Máximo de itens por execução.")

    p_ciclo = sub.add_parser(
        "shopee-ciclo",
        help="Ciclo agendado: usa fila existente ou busca melhor oferta Shopee e publica 1 item.",
    )
    p_ciclo.add_argument(
        "--nichos",
        type=Path,
        default=Path("data/nichos/casa_inteligente.txt"),
        help="Arquivo de termos de busca na Shopee.",
    )
    p_ciclo.add_argument("--limite", type=int, default=1)
    p_ciclo.add_argument("--mock", action="store_true")

    p_shopee = sub.add_parser("shopee-buscar", help="Busca produtos na Shopee Affiliate Open API.")
    p_shopee.add_argument("--termo", required=True, help="Palavra-chave de busca.")
    p_shopee.add_argument("--limite", type=int, default=5)

    p_cards = sub.add_parser(
        "gerar-cards-instagram",
        help="Gera imagens PNG 1080x1350 a partir de um *_instagram.md.",
    )
    p_cards.add_argument("--arquivo", type=Path, required=True, help="Caminho do *_instagram.md.")
    p_cards.add_argument("--slug", default="", help="Slug do produto (opcional).")
    p_cards.add_argument("--nicho", default="Casa Inteligente")

    p_pub_ig = sub.add_parser(
        "publicar-instagram",
        help="Publica carrossel no Instagram via Meta Graph API usando URLs do site.",
    )
    p_pub_ig.add_argument("--arquivo", type=Path, required=True, help="Caminho do *_instagram.md.")
    p_pub_ig.add_argument("--slug", default="", help="Slug do produto (opcional).")

    args = parser.parse_args()
    cfg = get_settings()

    if args.comando == "importar-texto":
        texto = args.arquivo.read_text(encoding="utf-8")
        llm = LLMClient(cfg, mock=args.mock)
        lote = importar_texto_para_lote(texto, llm=llm, settings=cfg, nicho_padrao=args.nicho)
        cfg.queue_dir.mkdir(parents=True, exist_ok=True)
        destino = cfg.queue_dir / f"{lote.slug}.json"
        destino.write_text(
            json.dumps(lote.model_dump(mode="json"), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"Importado para a fila: {destino}")

    elif args.comando == "importar-csv":
        llm = LLMClient(cfg, mock=args.mock)
        gerados = importar_csv_para_fila(args.arquivo, llm=llm, settings=cfg)
        print(f"{len(gerados)} produto(s) importado(s) para {cfg.queue_dir}")

    elif args.comando == "importar-feed-shopee":
        termos = args.nichos.read_text(encoding="utf-8").splitlines()
        llm = LLMClient(cfg, mock=args.mock)
        gerados = importar_feed_shopee_para_fila(
            feed_csv=args.arquivo,
            termos=termos,
            settings=cfg,
            llm=llm,
            top_n=args.top,
            nicho=args.nicho,
        )
        print(f"{len(gerados)} produto(s) do Feed Shopee enfileirado(s) em {cfg.queue_dir}:")
        for arq in gerados:
            print(f" - {arq}")

    elif args.comando == "rodar-fila":
        resumo = processar_fila(mock=args.mock, settings=cfg, limite=args.limite)
        print(
            f"Fila concluída: {resumo.total} total | "
            f"{resumo.aprovados} aprovado(s) | {resumo.reprovados} reprovado(s)."
        )
        for path in resumo.arquivos_blog:
            print(f" - Exportado para blog: {path}")

    elif args.comando == "shopee-ciclo":
        cfg.queue_dir.mkdir(parents=True, exist_ok=True)
        if not list(cfg.queue_dir.glob("*.json")):
            client = ShopeeAffiliateClient(cfg)
            if client.is_configured and args.nichos.exists():
                termos = args.nichos.read_text(encoding="utf-8").splitlines()
                llm = LLMClient(cfg, mock=args.mock)
                enfileirado = enfileirar_melhor_oferta_shopee(termos, settings=cfg, llm=llm)
                if enfileirado:
                    print(f"Oferta Shopee enfileirada automaticamente: {enfileirado}")
            else:
                print(
                    "Fila vazia e Shopee Open API não configurada; nada a processar nesta execução."
                )

        resumo = processar_fila(mock=args.mock, settings=cfg, limite=args.limite)
        print(
            f"Ciclo concluído: {resumo.total} processado(s) | "
            f"{resumo.aprovados} aprovado(s) | {resumo.reprovados} reprovado(s)."
        )
        for path in resumo.arquivos_blog:
            print(f" - Publicado em output/blog: {path}")

    elif args.comando == "shopee-buscar":
        client = ShopeeAffiliateClient(cfg)
        ofertas = client.search_products(args.termo, limit=args.limite)
        for item in ofertas:
            print(
                f"[{item.item_id}] {item.nome} | Nota {item.avaliacao_media:.1f} | "
                f"Vendas {item.vendas} | Comissão {item.comissao_pct:.1f}% | "
                f"Link afiliado: {item.url_afiliado}"
            )

    elif args.comando == "gerar-cards-instagram":
        ig_data = parse_instagram_markdown(args.arquivo.read_text(encoding="utf-8"))
        slug = args.slug or args.arquivo.stem.replace("_instagram", "")
        arquivos = gerar_cards_instagram(
            slides=ig_data.slides,
            slug=slug,
            output_root=cfg.social_assets_dir,
            nicho=args.nicho,
        )
        print(f"{len(arquivos)} card(s) gerado(s) em {cfg.social_assets_dir / slug}:")
        for arq in arquivos:
            print(f" - {arq}")

    elif args.comando == "publicar-instagram":
        publisher = InstagramPublisher(cfg)
        if not publisher.is_configured:
            print("Instagram Graph API não configurada (defina INSTAGRAM_USER_ID e INSTAGRAM_ACCESS_TOKEN).")
            return
        ig_data = parse_instagram_markdown(args.arquivo.read_text(encoding="utf-8"))
        slug = args.slug or args.arquivo.stem.replace("_instagram", "")
        pasta = cfg.social_assets_dir / slug
        imagens = sorted(pasta.glob("slide_*.png"), key=lambda p: int(p.stem.split("_")[1]))
        if len(imagens) < 2:
            imagens = gerar_cards_instagram(
                slides=ig_data.slides,
                slug=slug,
                output_root=cfg.social_assets_dir,
            )
        base = cfg.site_base_url.rstrip("/")
        urls = [f"{base}/social/{slug}/{img.name}" for img in imagens]
        res = publisher.publicar_carrossel(image_urls=urls, legenda=ig_data.legenda)
        print(f"Publicado no Instagram! media_id={res.media_id} ({res.total_slides} slides)")


if __name__ == "__main__":
    main()
