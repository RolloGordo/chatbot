"""Reglas de negocio de CompraFácil Trujillo (fuente única de verdad)."""
from __future__ import annotations

from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from .domain import Order

CANCELABLE_SIN_CARGO = ("pendiente", "pagado")
CANCELABLE_CON_CARGO = ("preparando",)
CARGO_PORCENTAJE = Decimal("0.05")
CARGO_MINIMO = Decimal("5.00")
PLAZO_REEMBOLSO_DIAS = 7
PLAZO_ABONO = "5 a 7 días hábiles desde la aprobación"

_CENT = Decimal("0.01")


def cancel_fee(order: Order) -> Decimal | None:
    """Cargo por cancelar; None si el pedido no es cancelable."""
    if order.status in CANCELABLE_SIN_CARGO:
        return Decimal("0.00")
    if order.status in CANCELABLE_CON_CARGO:
        fee = (order.total * CARGO_PORCENTAJE).quantize(_CENT, ROUND_HALF_UP)
        return max(fee, CARGO_MINIMO)
    return None


def refund_eligible(order: Order, now: datetime) -> tuple[bool, str]:
    if order.status == "entregado":
        if order.delivered_at and now - order.delivered_at <= timedelta(days=PLAZO_REEMBOLSO_DIAS):
            return True, "entregado_en_plazo"
        return False, "fuera_de_plazo"
    if order.status == "cancelado":
        return (True, "cancelado_pagado") if order.paid else (False, "sin_pago")
    return False, "no_entregado"


def refund_amount(order: Order) -> Decimal:
    return (order.total - (order.cancel_fee or Decimal("0"))).quantize(_CENT)
