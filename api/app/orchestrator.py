"""Decide intención, datos faltantes y herramienta de cada turno. Las acciones requieren confirmación explícita."""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field, replace
from datetime import datetime

from . import slots, tools
from .domain import ToolResult
from .intents import ALL_INTENTS, REQUIRED_SLOTS, detect
from .repo import Repo
from .state import ConversationState

Classifier = Callable[[str], Awaitable[str | None]]
OUT_OF_SCOPE = "otro"


@dataclass
class TurnPlan:
    state: ConversationState
    intent: str | None
    tool_result: ToolResult | None = None
    need: list[str] = field(default_factory=list)
    awaiting_confirmation: bool = False


def _slot(state: ConversationState, name: str) -> str | None:
    return getattr(state, name)


async def plan_turn(state: ConversationState, message: str, repo: Repo, now: datetime,
                    llm_classify: Classifier | None = None) -> TurnPlan:
    st = replace(state, turns=state.turns + 1)

    # 1. Acción pendiente: solo un "sí" claro la ejecuta; cualquier otra cosa la descarta.
    if st.pending_action:
        action, st.pending_action = st.pending_action, None
        if slots.is_affirmative(message):
            if action == "cancel":
                tr = tools.do_cancel(repo, st.order_code, st.email, "solicitado por el cliente en el chat")
            elif action == "cancel_refund":
                tr = tools.do_cancel_refund(repo, st.order_code, st.email, "solicitado por el cliente en el chat", now)
                if tr.ok:
                    st.refund_code = tr.data["refund"]["code"]
            else:
                tr = tools.do_refund(repo, st.order_code, st.email, "solicitado por el cliente en el chat", now)
                if tr.ok:
                    st.refund_code = tr.data["refund"]["code"]
            return TurnPlan(st, st.intent, tr)
        if slots.is_negative(message):
            return TurnPlan(st, st.intent, None, ["accion_cancelada"])

    # 2. Datos del mensaje.
    nuevos = {"order_code": slots.extract_order_code(message), "email": slots.extract_email(message),
              "refund_code": slots.extract_refund_code(message)}
    for k, v in nuevos.items():
        if v:
            setattr(st, k, v)
    aporta_datos = any(nuevos.values())

    # 3. Intención.
    det = detect(message)
    intent = det.intent
    if intent is None and "cargo" in det.cues and st.intent in ("cancel_order", "check_cancellation_fee"):
        intent = "check_cancellation_fee"
    if intent is None and aporta_datos and st.intent in REQUIRED_SLOTS:
        intent = st.intent
    if intent is None and llm_classify is not None:
        c = await llm_classify(message)
        intent = c if c in ALL_INTENTS or c == OUT_OF_SCOPE else None
    if intent is None:
        return TurnPlan(st, None, None, ["aclaracion"])
    st.intent = intent

    # 4. Datos faltantes. El estado de un reembolso también se encuentra a partir del pedido.
    if intent == "track_refund" and not st.refund_code and st.order_code and st.email:
        st.refund_code = tools.refund_code_for_order(repo, st.order_code, st.email)
    need = [s for s in REQUIRED_SLOTS.get(intent, []) if not _slot(st, s)]
    if need:
        return TurnPlan(st, intent, None, need)

    # 5. Herramienta.
    tr: ToolResult | None = None
    awaiting = False
    if intent in ("track_order", "check_cancellation_fee"):
        tr = tools.lookup_order(repo, st.order_code, st.email)
    elif intent == "cancel_order":
        tr = tools.preview_cancel(repo, st.order_code, st.email)
        awaiting = bool(tr.data.get("cancelable"))
        st.pending_action = "cancel" if awaiting else None
    elif intent == "get_refund":
        tr = tools.preview_refund(repo, st.order_code, st.email, now)
        if tr.data.get("eligible"):
            awaiting, st.pending_action = True, "refund"
        elif tr.data.get("alternativa"):  # pagado y sin enviar: cancelar y reembolsar con un solo "sí"
            alt = tr.data["alternativa"]
            # El modelo conoce bien la vista previa de una cancelación: se la presenta así, con el reembolso incluido.
            tr = tools.preview_cancel(repo, st.order_code, st.email)
            tr.data["reembolso"] = {"posible": True, "monto": alt["monto_reembolso"],
                                    "como": "se solicita automáticamente al confirmar la cancelación"}
            tr.data["accion_propuesta"] = alt["descripcion"]
            awaiting, st.pending_action = True, "cancel_refund"
        else:
            st.pending_action = None
    elif intent == "track_refund":
        tr = tools.lookup_refund(repo, st.refund_code, st.email)
    elif intent == "product_search":
        tr = tools.find_products(repo, message)
    return TurnPlan(st, intent, tr, [], awaiting)
