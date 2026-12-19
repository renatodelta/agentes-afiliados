"""Cliente oficial da Instagram Graph API (Meta) para publicar carrosséis."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

from .config import Settings

META_GRAPH_BASE = "https://graph.facebook.com/v21.0"


@dataclass(frozen=True)
class ResultadoPublicacaoInstagram:
    """Resultado de uma publicação de carrossel no Instagram."""

    media_id: str
    total_slides: int


class InstagramPublisher:
    """Publica carrosséis no Instagram via Meta Graph API usando URLs públicas HTTPS."""

    def __init__(self, settings: Settings, timeout: int = 30) -> None:
        self.user_id = settings.instagram_user_id.strip()
        self.access_token = settings.instagram_access_token.strip()
        self.timeout = timeout

    @property
    def is_configured(self) -> bool:
        """Indica se INSTAGRAM_USER_ID e INSTAGRAM_ACCESS_TOKEN estão configurados."""
        return bool(self.user_id and self.access_token)

    def _post_form(self, path: str, params: dict[str, str]) -> dict:
        payload = dict(params)
        payload["access_token"] = self.access_token
        encoded = urllib.parse.urlencode(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{META_GRAPH_BASE}/{path.lstrip('/')}",
            data=encoded,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Erro HTTP {exc.code} na Instagram Graph API: {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Falha de rede na Instagram Graph API: {exc.reason}") from exc

    def publicar_carrossel(
        self,
        image_urls: list[str],
        legenda: str,
    ) -> ResultadoPublicacaoInstagram:
        """Cria containers dos slides, agrupa em carrossel e publica no feed."""
        if not self.is_configured:
            raise RuntimeError(
                "INSTAGRAM_USER_ID e INSTAGRAM_ACCESS_TOKEN não configurados no .env."
            )
        if len(image_urls) < 2:
            raise ValueError("Carrossel do Instagram exige pelo menos 2 imagens públicas.")

        children_ids: list[str] = []
        for url in image_urls[:10]:
            item = self._post_form(
                f"{self.user_id}/media",
                {"image_url": url, "is_carousel_item": "true"},
            )
            children_ids.append(item["id"])

        carousel = self._post_form(
            f"{self.user_id}/media",
            {
                "media_type": "CAROUSEL",
                "children": ",".join(children_ids),
                "caption": legenda[:2200],
            },
        )
        published = self._post_form(
            f"{self.user_id}/media_publish",
            {"creation_id": carousel["id"]},
        )
        return ResultadoPublicacaoInstagram(
            media_id=str(published.get("id", "")),
            total_slides=len(children_ids),
        )
