"""Testes da automação: importador CSV/texto, Shopee Open API, exportador e fila em lote."""

from __future__ import annotations

import hashlib
from pathlib import Path

from agentes_afiliados.agents.coletor import build_affiliate_url
from agentes_afiliados.agents.importador import importar_csv_para_fila
from agentes_afiliados.automator import _selecionar_arquivos_diversos, processar_fila
from agentes_afiliados.config import Settings
from agentes_afiliados.llm_client import LLMClient
from agentes_afiliados.shopee_api import ShopeeAffiliateClient, ShopeeOferta
from agentes_afiliados.shopee_discovery import calcular_score_atratividade, ranquear_ofertas
from agentes_afiliados.shopee_feed import filtrar_feed_shopee


def test_shopee_signature_format() -> None:
    cfg = Settings(shopee_app_id="123456", shopee_app_secret="segredo")
    client = ShopeeAffiliateClient(cfg)
    payload = '{"query":"{ping}"}'
    ts = 1700000000
    expected = hashlib.sha256(f"123456{ts}{payload}segredo".encode("utf-8")).hexdigest()
    assert client.build_signature(payload, ts) == expected


def test_importar_csv_e_processar_fila_mock(tmp_path: Path) -> None:
    csv_file = tmp_path / "produtos.csv"
    csv_file.write_text(
        "nome,marca,nicho,palavra_chave_seo,url,especificacoes,avaliacoes_brutas,alternativa_nome,alternativa_url\n"
        '"Tomada Smart Wi-Fi 16A","Ekaza","Casa Inteligente","tomada smart 16a vale a pena",'
        '"https://www.amazon.com.br/dp/B099","Wi-Fi 2.4 GHz; Medidor de energia",'
        '"2 estrelas: esquenta acima de 10A continuos.","Tomada Zigbee 20A","https://s.shopee.com.br/9fNLcbHsI5"\n',
        encoding="utf-8",
    )

    cfg = Settings(
        amazon_affiliate_tag="calculadora02-20",
        shopee_affiliate_params="utm_source=an_18347360325&utm_medium=affiliates",
        output_dir=tmp_path / "output",
        queue_dir=tmp_path / "fila",
        processed_dir=tmp_path / "processados",
        blog_export_dir=tmp_path / "output" / "blog",
    )

    llm = LLMClient(cfg, mock=True)
    gerados = importar_csv_para_fila(csv_file, llm=llm, settings=cfg)
    assert len(gerados) == 1
    assert gerados[0].exists()

    resumo = processar_fila(mock=True, settings=cfg)
    assert resumo.total == 1
    assert resumo.aprovados == 1
    assert resumo.reprovados == 0
    assert len(resumo.arquivos_blog) == 1

    blog_md = resumo.arquivos_blog[0].read_text(encoding="utf-8")
    assert blog_md.startswith("---\n")
    assert "affiliate_disclosure: true" in blog_md
    assert "tag=calculadora02-20" in blog_md
    assert not list(cfg.queue_dir.glob("*.json"))
    assert len(list(cfg.processed_dir.glob("*.json"))) == 1
    assert (cfg.blog_export_dir / f"{resumo.arquivos_blog[0].stem}_instagram.md").exists()


def test_ranquear_ofertas_shopee_prioriza_demanda_e_comissao() -> None:
    ofertas = [
        ShopeeOferta(
            item_id="1",
            nome="Interruptor Wi-Fi Popular",
            marca="Ekaza",
            avaliacao_media=4.6,
            vendas=1200,
            comissao_pct=8.0,
            url_produto="https://shopee.com.br/a",
            url_afiliado="https://s.shopee.com.br/aaa",
        ),
        ShopeeOferta(
            item_id="2",
            nome="Produto Nota Baixa",
            marca="X",
            avaliacao_media=3.2,
            vendas=5000,
            comissao_pct=15.0,
            url_produto="https://shopee.com.br/b",
            url_afiliado="https://s.shopee.com.br/bbb",
        ),
        ShopeeOferta(
            item_id="3",
            nome="Fechadura Digital Sem Neutro",
            marca="Zemismart",
            avaliacao_media=4.7,
            vendas=300,
            comissao_pct=5.0,
            url_produto="https://shopee.com.br/c",
            url_afiliado="https://s.shopee.com.br/ccc",
        ),
    ]
    assert calcular_score_atratividade(ofertas[1]) == 0.0
    ranqueadas = ranquear_ofertas(ofertas, slugs_existentes={"fechadura-digital-sem-neutro"})
    assert len(ranqueadas) == 1
    assert ranqueadas[0].oferta.item_id == "1"


def test_filtrar_feed_shopee_e_an_redir_url(tmp_path: Path) -> None:
    feed = tmp_path / "feed.csv"
    feed.write_text(
        "shop_rating,itemid,sale_price,item_rating,global_category3,discount_percentage,description,title,like,shop_name,product_link,product_short link\n"
        '4.90,111,120,4.65,Smart Home,20,"Interruptor Wi-Fi 2.4GHz","Interruptor Inteligente Wi-Fi 3 Teclas Tuya",150,"Loja Smart","https://shopee.com.br/p/111","https://shope.ee/an_redir?origin_link=https%3A%2F%2Fshopee.com.br%2Fp%2F111"\n'
        '4.90,222,50,4.90,Tools,10,"Chave de fenda","Chave de Fenda Simples",200,"Loja Ferramentas","https://shopee.com.br/p/222","https://shope.ee/an_redir?origin_link=https%3A%2F%2Fshopee.com.br%2Fp%2F222"\n',
        encoding="utf-8-sig",
    )

    itens = filtrar_feed_shopee(feed, termos=["interruptor inteligente wifi"], top_n=5)
    assert len(itens) == 1
    assert itens[0].itemid == "111"

    cfg = Settings(shopee_affiliate_params="affiliate_id=18347360325&sub_id=blog")
    url_final = build_affiliate_url(itens[0].url, "shopee", cfg)
    assert "affiliate_id=18347360325" in url_final
    assert "sub_id=blog" in url_final


def test_selecionar_arquivos_diversos_alterna_tipos(tmp_path: Path) -> None:
    arquivos = [
        tmp_path / "interruptor-wi-fi-1.json",
        tmp_path / "interruptor-wi-fi-2.json",
        tmp_path / "modulo-cortina-zigbee.json",
        tmp_path / "tomada-inteligente-16a.json",
    ]
    selecionados = _selecionar_arquivos_diversos(
        arquivos, tipos_recentes=["tomada", "interruptor"], limite=2
    )
    assert [p.name for p in selecionados] == [
        "modulo-cortina-zigbee.json",
        "interruptor-wi-fi-1.json",
    ]
