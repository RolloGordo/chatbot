"""Cliente OpenAI-compatible para el servidor vLLM (Modal) o llama.cpp (respaldo)."""
from __future__ import annotations

import json
from collections.abc import AsyncIterator

import httpx

GEN_PARAMS = {"temperature": 0.3, "top_p": 0.9, "max_tokens": 320}


class LLMUnavailable(Exception):
    """El servidor del modelo está frío, caído o respondió con error."""


class LLMClient:
    def __init__(self, base_url: str, api_key: str, model: str, connect_timeout: float = 60.0):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.headers = {"Authorization": f"Bearer {api_key}"}
        self.timeout = httpx.Timeout(120.0, connect=connect_timeout)

    async def stream(self, messages: list[dict]) -> AsyncIterator[str]:
        body = {"model": self.model, "messages": messages, "stream": True, **GEN_PARAMS}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as c:
                async with c.stream("POST", f"{self.base_url}/v1/chat/completions",
                                    headers=self.headers, json=body) as r:
                    if r.status_code != 200:
                        raise LLMUnavailable(f"HTTP {r.status_code}")
                    async for line in r.aiter_lines():
                        if not line.startswith("data: ") or line == "data: [DONE]":
                            continue
                        delta = json.loads(line[6:])["choices"][0].get("delta", {}).get("content")
                        if delta:
                            yield delta
        except httpx.HTTPError as e:
            raise LLMUnavailable(str(e)) from e

    async def complete(self, messages: list[dict], **kw) -> str:
        body = {"model": self.model, "messages": messages, **GEN_PARAMS, **kw}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as c:
                r = await c.post(f"{self.base_url}/v1/chat/completions", headers=self.headers, json=body)
        except httpx.HTTPError as e:
            raise LLMUnavailable(str(e)) from e
        if r.status_code != 200:
            raise LLMUnavailable(f"HTTP {r.status_code}")
        return r.json()["choices"][0]["message"]["content"]

    async def health(self) -> str:
        """Consulta /health (y de paso despierta el contenedor en Modal)."""
        try:
            async with httpx.AsyncClient(timeout=2.0) as c:
                r = await c.get(f"{self.base_url}/health")
        except httpx.HTTPError:
            return "cold"
        if r.status_code == 200:
            return "ok"
        return "cold" if r.status_code in (502, 503, 504) else "down"


def make_embed(url: str, api_key: str):
    async def embed(texts: list[str], kind: str) -> list[list[float]]:
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0, connect=10.0)) as c:
            r = await c.post(f"{url.rstrip('/')}/embed", headers={"Authorization": f"Bearer {api_key}"},
                             json={"texts": texts, "kind": kind})
        r.raise_for_status()
        return r.json()["vectors"]
    return embed
