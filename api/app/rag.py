"""Recuperación de políticas y ejemplos de referencia (pgvector), con respaldo determinista."""
from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from typing import Protocol

from .policies import POLICY_DOCS, policies_for_intent

log = logging.getLogger(__name__)

EmbedFn = Callable[[list[str], str], Awaitable[list[list[float]]]]
SIN_CONTEXTO = {"greeting", None}
SIN_EJEMPLOS = {"product_search", "otro"}
MAX_POLITICAS = 2


class VectorStore(Protocol):
    async def match_policies(self, vec: list[float], k: int) -> list[dict]: ...
    async def match_examples(self, vec: list[float], intent: str | None, k: int) -> list[dict]: ...
    async def examples_by_intent(self, intent: str, k: int) -> list[dict]: ...


def _agregar(destino: list[dict], nuevas: list[dict]) -> None:
    vistos = {p["slug"] for p in destino}
    for p in nuevas:
        if p["slug"] not in vistos and len(destino) < MAX_POLITICAS:
            destino.append({"slug": p["slug"], "title": p["title"], "body": p["body"]})
            vistos.add(p["slug"])


class Retriever:
    def __init__(self, embed: EmbedFn, store: VectorStore):
        self.embed = embed
        self.store = store

    async def retrieve(self, query: str, intent: str | None,
                       k_policies: int = 2, k_examples: int = 2) -> tuple[list[dict], list[dict]]:
        if intent in SIN_CONTEXTO:
            return [], []
        politicas: list[dict] = []
        _agregar(politicas, policies_for_intent(intent))
        if intent == "otro":
            _agregar(politicas, [d for d in POLICY_DOCS if d["slug"] == "contacto"])
        try:
            vec = (await self.embed([query], "query"))[0]
        except Exception as e:  # servicio frío o caído: respaldo sin embeddings
            log.warning("embeddings no disponibles: %s", e)
            ejemplos = [] if intent in SIN_EJEMPLOS else await self.store.examples_by_intent(intent, k_examples)
            return politicas, ejemplos
        if not politicas:  # el modelo se entrenó con la política de la intención; la semántica solo si no hay
            _agregar(politicas, await self.store.match_policies(vec, k_policies))
        ejemplos = [] if intent in SIN_EJEMPLOS else await self.store.match_examples(vec, intent, k_examples)
        return politicas, ejemplos
