"""Cliente LLM com suporte a structured output (Gemini) e modo mock offline."""

from __future__ import annotations

import time
from typing import TypeVar
from pydantic import BaseModel

from .config import Settings

T = TypeVar("T", bound=BaseModel)


class LLMClient:
    """Abstração simples para chamadas estruturadas de LLM."""

    def __init__(self, settings: Settings, mock: bool = False) -> None:
        self.settings = settings
        self.mock = mock
        self._client = None

        if not self.mock:
            if not self.settings.gemini_api_key:
                raise ValueError(
                    "GEMINI_API_KEY não configurada. Defina no .env ou use --mock para testar."
                )
            from google import genai

            self._client = genai.Client(api_key=self.settings.gemini_api_key)

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: type[T],
    ) -> T:
        """Gera uma resposta estruturada validada pelo schema Pydantic."""
        if self.mock:
            raise RuntimeError("Chamada de LLM não esperada em modo mock direto.")

        from google.genai import errors, types

        atrasos = (5, 15, 30)
        for tentativa in range(len(atrasos) + 1):
            try:
                response = self._client.models.generate_content(
                    model=self.settings.gemini_model,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        response_mime_type="application/json",
                        response_schema=schema,
                        temperature=0.3,
                    ),
                )
                return schema.model_validate_json(response.text)
            except (errors.ServerError, errors.APIError) as exc:
                status = getattr(exc, "code", None)
                if tentativa >= len(atrasos) or (status not in (429, 500, 502, 503, 504)):
                    raise
                time.sleep(atrasos[tentativa])

        raise RuntimeError("Falha inesperada após retentativas no Gemini.")
