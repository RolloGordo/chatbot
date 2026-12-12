"""Configuración desde variables de entorno."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    supabase_url: str
    supabase_key: str
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    embed_url: str
    web_origin: str

    @classmethod
    def from_env(cls) -> "Settings":
        e = os.environ.get
        return cls(
            supabase_url=e("SUPABASE_URL", ""), supabase_key=e("SUPABASE_SERVICE_ROLE_KEY", ""),
            llm_base_url=e("LLM_BASE_URL", ""), llm_api_key=e("LLM_API_KEY", ""),
            llm_model=e("LLM_MODEL", "comprafacil-qwen3-4b"), embed_url=e("EMBED_URL", ""),
            web_origin=e("WEB_ORIGIN", ""),
        )
