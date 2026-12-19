"""Cliente oficial da Shopee Affiliate Open API (GraphQL)."""

from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from .config import Settings

SHOPEE_GRAPHQL_ENDPOINT = "https://open-api.affiliate.shopee.com.br/graphql"


@dataclass(frozen=True)
class ShopeeOferta:
    """Produto retornado pela busca da Shopee Affiliate Open API."""

    item_id: str
    nome: str
    marca: str
    avaliacao_media: float
    vendas: int
    comissao_pct: float
    url_produto: str
    url_afiliado: str


class ShopeeAffiliateClient:
    """Cliente autenticado via assinatura SHA256 para a Shopee Affiliate Open API."""

    def __init__(
        self,
        settings: Settings,
        endpoint: str = SHOPEE_GRAPHQL_ENDPOINT,
        timeout: int = 20,
    ) -> None:
        self.app_id = settings.shopee_app_id.strip()
        self.app_secret = settings.shopee_app_secret.strip()
        self.endpoint = endpoint
        self.timeout = timeout

    @property
    def is_configured(self) -> bool:
        """Indica se App ID e App Secret da Shopee estão configurados."""
        return bool(self.app_id and self.app_secret)

    def build_signature(self, payload: str, timestamp: int) -> str:
        """Gera a assinatura SHA256 exigida pela Shopee Open API."""
        raw = f"{self.app_id}{timestamp}{payload}{self.app_secret}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _post_graphql(self, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self.is_configured:
            raise RuntimeError(
                "SHOPEE_APP_ID e SHOPEE_APP_SECRET não configurados no .env. "
                "Obtenha-os no painel de Afiliados da Shopee em Ferramentas > Open API."
            )

        body: dict[str, Any] = {"query": query}
        if variables:
            body["variables"] = variables

        payload = json.dumps(body, separators=(",", ":"), ensure_ascii=False)
        timestamp = int(time.time())
        signature = self.build_signature(payload, timestamp)
        auth_header = (
            f"SHA256 Credential={self.app_id}, Timestamp={timestamp}, Signature={signature}"
        )

        req = urllib.request.Request(
            self.endpoint,
            data=payload.encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": auth_header,
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Erro HTTP {exc.code} na Shopee Open API: {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Falha de rede ao consultar Shopee Open API: {exc.reason}") from exc

        if data.get("errors"):
            raise RuntimeError(f"Erro GraphQL Shopee Open API: {data['errors']}")

        return data.get("data", {})

    def generate_short_link(self, origin_url: str, sub_ids: list[str] | None = None) -> str:
        """Gera um link curto oficial s.shopee.com.br para a URL informada."""
        mutation = """
        mutation GenerateShortLink($input: ShortLinkInput!) {
          generateShortLink(input: $input) {
            shortLink
          }
        }
        """
        short_input: dict[str, Any] = {"originUrl": origin_url}
        if sub_ids:
            short_input["subIds"] = sub_ids[:5]

        data = self._post_graphql(mutation, {"input": short_input})
        short_link = (data.get("generateShortLink") or {}).get("shortLink", "")
        if not short_link:
            raise RuntimeError("Shopee Open API não retornou shortLink.")
        return short_link

    def search_products(self, keyword: str, limit: int = 10) -> list[ShopeeOferta]:
        """Busca ofertas na Shopee ordenadas por volume de vendas."""
        query = """
        query ProductOfferV2($keyword: String, $limit: Int, $sortType: Int) {
          productOfferV2(keyword: $keyword, limit: $limit, sortType: $sortType) {
            nodes {
              itemId
              productName
              shopName
              ratingStar
              sales
              commissionRate
              productLink
              offerLink
            }
          }
        }
        """
        data = self._post_graphql(
            query,
            {"keyword": keyword, "limit": max(1, min(limit, 50)), "sortType": 2},
        )
        nodes = (data.get("productOfferV2") or {}).get("nodes") or []
        ofertas: list[ShopeeOferta] = []
        for node in nodes:
            ofertas.append(
                ShopeeOferta(
                    item_id=str(node.get("itemId", "")),
                    nome=str(node.get("productName", "")),
                    marca=str(node.get("shopName", "")),
                    avaliacao_media=float(node.get("ratingStar") or 0.0),
                    vendas=int(node.get("sales") or 0),
                    comissao_pct=float(node.get("commissionRate") or 0.0) * 100,
                    url_produto=str(node.get("productLink", "")),
                    url_afiliado=str(node.get("offerLink", "")),
                )
            )
        return ofertas
