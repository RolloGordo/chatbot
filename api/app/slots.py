"""Extracción de datos del mensaje del cliente."""
from __future__ import annotations

import re

from .repo import normalizar

_ORDER_PATTERNS = [
    re.compile(r"\bcf[\s\-]*(\d{4,6})\b", re.I),
    re.compile(r"\b(?:pedido|orden|compra|order)\s*(?:n(?:ro|o|°|º)?\.?\s*)?#?\s*(\d{4,6})\b", re.I),
    re.compile(r"#\s*(\d{4,6})\b"),
]
_REFUND = re.compile(r"\brf[\s\-]*(\d{4,6})\b", re.I)
_EMAIL = re.compile(r"[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+")
_AFIRM = re.compile(r"^(si|sip|dale|ok|okay|okey|confirmo|confirmado|de acuerdo|claro|hazlo|adelante|procede|"
                    r"correcto|perfecto|yes|va|listo)\b")
_NEG = re.compile(r"^(no|nop|nel|mejor no|olvidalo|dejalo|para nada|todavia no|aun no)\b")


def extract_order_code(text: str) -> str | None:
    for p in _ORDER_PATTERNS:
        m = p.search(text)
        if m:
            return f"CF-{m.group(1)}"
    return None


def extract_refund_code(text: str) -> str | None:
    m = _REFUND.search(text)
    return f"RF-{m.group(1)}" if m else None


def extract_email(text: str) -> str | None:
    m = _EMAIL.search(text)
    return m.group(0).lower() if m else None


def _limpio(text: str) -> str:
    return " ".join(re.sub(r"[^\w\s?¿]", " ", normalizar(text)).split())


def is_affirmative(text: str) -> bool:
    t = _limpio(text)
    return "?" not in t and "¿" not in t and len(t.split()) <= 6 and bool(_AFIRM.match(t)) and not is_negative(text)


def is_negative(text: str) -> bool:
    return bool(_NEG.match(_limpio(text)))
