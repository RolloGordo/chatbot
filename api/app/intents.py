"""Intenciones del alcance y datos requeridos por cada una."""
from __future__ import annotations

SCOPE_INTENTS = (
    "track_order", "cancel_order", "check_cancellation_fee",
    "get_refund", "track_refund", "check_refund_policy",
)

REQUIRED_SLOTS: dict[str, list[str]] = {
    "track_order": ["order_code", "email"],
    "cancel_order": ["order_code", "email"],
    "check_cancellation_fee": ["order_code", "email"],
    "get_refund": ["order_code", "email"],
    "track_refund": ["refund_code", "email"],
    "check_refund_policy": [],
}

import re
from dataclasses import dataclass, field

from .repo import normalizar

ALL_INTENTS = SCOPE_INTENTS + ("product_search", "greeting")


@dataclass
class IntentResult:
    intent: str | None
    score: float
    cues: list[str] = field(default_factory=list)


_P = {k: re.compile(v) for k, v in {
    "dinero": r"(reembols\w*|refund|devuelv\w* (el |mi )?(dinero|plata)|me devuelvan|devoluci\w* (de|del) (mi )?dinero|"
              r"reintegr\w*|mi plata|mi dinero)",
    "cancelar": r"(cancel\w*|anul\w*)",
    "cargo": r"(cuanto (me )?(cobran|cuesta|sale)|cargo|costo|penalidad|comision|\bfee\b|cobr\w*|pagar algo)",
    "estado": r"(estado|como va|seguimiento|ya (me )?(llego|abonaron|devolvieron|depositaron)|"
              r"cuando (me )?(llega|abonan|devuelven|depositan|reembolsan)|track|status|novedad|avance|aprobad\w*)",
    "politica": r"(politica|condiciones|plazo|cuantos dias|en que casos|puedo devolver|se puede devolver|"
                r"devoluci\w*|return policy|garantia)",
    "donde": r"(donde (esta|anda|va|queda)|cuando llega|llegara|no (me )?(ha )?llega\w*|demora|rastre\w*|where is|"
             r"track my|estado de mi (pedido|orden|compra|paquete))",
    "pedido": r"(pedido|orden|compra|paquete|envio|order)",
    "producto": r"(\btienen\b|\bvenden\b|\bbusco\b|buscando|\bhay\b|quiero comprar|recomiend\w*|precio de|"
                r"cuanto cuesta (el|la|un|una)|necesito (un|una|unos|unas)\b)",
    "saludo": r"^(hola|buenas|buenos dias|buenas tardes|buenas noches|hey|hi|hello)\b",
}.items()}


def detect(text: str) -> IntentResult:
    t = normalizar(text)
    hits = [k for k, p in _P.items() if p.search(t)]
    h = set(hits)

    def r(intent: str) -> IntentResult:
        return IntentResult(intent, 1.0, hits)

    if "dinero" in h and ("estado" in h or re.search(r"\brf[\s\-]*\d{4}", t)):
        return r("track_refund")
    if "cancelar" in h and "cargo" in h:
        return r("check_cancellation_fee")
    if "dinero" in h and re.search(r"(politica|condiciones|en que casos|cuantos dias|plazo para)", t):
        return r("check_refund_policy")
    if "dinero" in h:
        return r("get_refund")
    if "cancelar" in h:
        return r("cancel_order")
    if "politica" in h and "pedido" not in h:
        return r("check_refund_policy")
    if "donde" in h or ("estado" in h and "pedido" in h):
        return r("track_order")
    if "producto" in h:
        return r("product_search")
    if "saludo" in h and len(t.split()) <= 4:
        return r("greeting")
    return IntentResult(None, 0.0, hits)
