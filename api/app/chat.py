"""Servicio de chat: un turno = orquestación + recuperación + prompt + generación en streaming."""
from __future__ import annotations

import json
import logging
import re
import time
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field, replace
from datetime import datetime

from . import slots
from .intents import ALL_INTENTS
from .llm import LLMUnavailable
from .orchestrator import OUT_OF_SCOPE, plan_turn
from .prompt import build_context_block, build_messages
from .rag import Retriever
from .salida import pulir
from .state import ConversationState

log = logging.getLogger(__name__)
TTL_SEGUNDOS = 2 * 60 * 60
HISTORIAL_MAX = 12

CLASIFICADOR = (
    "Clasifica el mensaje de un cliente de una tienda en línea de productos para el hogar. "
    "Responde SOLO con JSON {\"intent\": X} donde X es una de: "
    + ", ".join(ALL_INTENTS) + f", {OUT_OF_SCOPE} (pedido claro pero fuera de esas opciones) o none (ambiguo)."
)


@dataclass
class Sesion:
    state: ConversationState = field(default_factory=ConversationState)
    history: list[dict] = field(default_factory=list)
    expira: float = 0.0


class ChatService:
    def __init__(self, repo, llm, retriever: Retriever, now: Callable[[], datetime]):
        self.repo, self.llm, self.retriever, self.now = repo, llm, retriever, now
        self.sesiones: dict[str, Sesion] = {}

    def _sesion(self, cid: str | None, user_agent: str) -> tuple[str, Sesion]:
        ahora = time.time()
        for k in [k for k, s in self.sesiones.items() if s.expira < ahora]:
            del self.sesiones[k]
        if not cid or cid not in self.sesiones:
            cid = self.repo.create_conversation(user_agent)
            self.sesiones[cid] = Sesion()
        s = self.sesiones[cid]
        s.expira = ahora + TTL_SEGUNDOS
        return cid, s

    async def clasificar(self, mensaje: str) -> str | None:
        try:
            out = await self.llm.complete([{"role": "system", "content": CLASIFICADOR},
                                           {"role": "user", "content": mensaje}], temperature=0, max_tokens=20)
        except LLMUnavailable:
            return None
        m = re.search(r'"intent"\s*:\s*"([a-z_]+)"', out)
        return m.group(1) if m else None

    async def turno(self, cid: str | None, mensaje: str, user_agent: str = "",
                    pedido_reciente: dict | None = None) -> AsyncIterator[tuple[str, dict]]:
        t0 = time.time()
        cid, s = self._sesion(cid, user_agent)
        # Lo que el usuario hizo en la web (comprar o consultar un pedido) completa los datos que falten,
        # salvo que el mensaje traiga otro código de pedido.
        nombrado = slots.extract_order_code(mensaje)
        para_modelo = mensaje
        if pedido_reciente and not s.state.order_code and nombrado in (None, pedido_reciente["code"]):
            s.state = replace(s.state, order_code=pedido_reciente["code"], email=s.state.email or pedido_reciente["email"])
            # El modelo ve los datos como si el cliente los hubiera escrito (así se entrenó); el registro guarda el original.
            para_modelo = f"{mensaje} (Mi pedido es {s.state.order_code} y mi correo es {s.state.email}.)"
        plan = await plan_turn(s.state, mensaje, self.repo, self.now(), llm_classify=self.clasificar)
        s.state = plan.state
        politicas, ejemplos = await self.retriever.retrieve(mensaje, plan.intent)
        tr = plan.tool_result.to_dict() if plan.tool_result else None
        # Mismo formato que el entrenamiento: con datos de la tienda, sin ejemplos ni historial (los datos ya dicen
        # todo); sin datos, solo el último intercambio.
        if tr:
            ejemplos = []
        historial = [] if tr else s.history[-2:]
        ctx = build_context_block(tr, politicas, ejemplos, need=plan.need,
                                  awaiting_confirmation=plan.awaiting_confirmation)
        if plan.awaiting_confirmation and plan.state.pending_action == "cancel_refund":
            # El reembolso aún no aplica (pedido sin enviar): el modelo explica la propuesta como respuesta a esta pregunta.
            para_modelo += " ¿Pueden cancelar el pedido y devolverme el dinero?"
        messages = build_messages(ctx, historial, para_modelo)
        self.repo.log_message(cid, "user", mensaje, plan.intent, tr and tr["name"])
        fuentes = ([{"type": "herramienta", "id": tr["name"], "title": tr["name"]}] if tr else []) + \
                  [{"type": "politica", "id": p["slug"], "title": p["title"]} for p in politicas] + \
                  [{"type": "ejemplo", "id": e["id"], "title": e["instruction"][:60]} for e in ejemplos]
        yield "meta", {"conversation_id": cid, "intent": plan.intent, "tool": tr and tr["name"],
                       "need": plan.need, "awaiting_confirmation": plan.awaiting_confirmation, "sources": fuentes}
        partes: list[str] = []
        try:
            async for t in pulir(self.llm.stream(messages), primer_turno=not s.history):
                partes.append(t)
                yield "token", {"t": t}
        except LLMUnavailable as e:
            log.warning("LLM no disponible: %s", e)
            yield "error", {"code": "llm_unavailable", "retry": True}
            return
        except Exception:
            log.exception("error generando respuesta")
            yield "error", {"code": "internal", "retry": True}
            return
        texto = "".join(partes).strip()
        latencia = int((time.time() - t0) * 1000)
        mid = self.repo.log_message(cid, "assistant", texto, plan.intent, tr and tr["name"], latencia)
        s.history = (s.history + [{"role": "user", "content": para_modelo},
                                  {"role": "assistant", "content": texto}])[-HISTORIAL_MAX:]
        yield "done", {"message_id": mid, "latency_ms": latencia}


def json_dumps(d: dict) -> str:
    return json.dumps(d, ensure_ascii=False)
