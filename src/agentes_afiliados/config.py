"""Configurações centrais carregadas via variáveis de ambiente."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    """Configurações de execução do pipeline e regras de afiliados."""

    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    amazon_affiliate_tag: str = os.getenv("AMAZON_AFFILIATE_TAG", "seu-id-20")
    shopee_affiliate_params: str = os.getenv(
        "SHOPEE_AFFILIATE_PARAMS", "utm_source=blog&utm_medium=afiliado"
    )
    shopee_app_id: str = os.getenv("SHOPEE_APP_ID", "")
    shopee_app_secret: str = os.getenv("SHOPEE_APP_SECRET", "")
    instagram_user_id: str = os.getenv("INSTAGRAM_USER_ID", "")
    instagram_access_token: str = os.getenv("INSTAGRAM_ACCESS_TOKEN", "")
    site_base_url: str = os.getenv("SITE_BASE_URL", "https://agentes-afiliados.pages.dev")
    output_dir: Path = BASE_DIR / "output"
    queue_dir: Path = BASE_DIR / "data" / "fila"
    processed_dir: Path = BASE_DIR / "data" / "processados"
    blog_export_dir: Path = BASE_DIR / "output" / "blog"
    social_assets_dir: Path = BASE_DIR / "blog" / "public" / "social"


def get_settings() -> Settings:
    """Retorna uma instância atualizada das configurações."""
    return Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        amazon_affiliate_tag=os.getenv("AMAZON_AFFILIATE_TAG", "seu-id-20"),
        shopee_affiliate_params=os.getenv(
            "SHOPEE_AFFILIATE_PARAMS", "utm_source=blog&utm_medium=afiliado"
        ),
        shopee_app_id=os.getenv("SHOPEE_APP_ID", ""),
        shopee_app_secret=os.getenv("SHOPEE_APP_SECRET", ""),
        instagram_user_id=os.getenv("INSTAGRAM_USER_ID", ""),
        instagram_access_token=os.getenv("INSTAGRAM_ACCESS_TOKEN", ""),
        site_base_url=os.getenv("SITE_BASE_URL", "https://agentes-afiliados.pages.dev"),
        output_dir=BASE_DIR / "output",
        queue_dir=BASE_DIR / "data" / "fila",
        processed_dir=BASE_DIR / "data" / "processados",
        blog_export_dir=BASE_DIR / "output" / "blog",
        social_assets_dir=BASE_DIR / "blog" / "public" / "social",
    )
