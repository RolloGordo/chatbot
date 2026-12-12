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
