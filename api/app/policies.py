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


STORE_INFO = {
    "nombre": "CompraFácil Trujillo",
    "web": "chatbot-two-murex.vercel.app",
    "telefono": "(044) 555-0123",
    "correo": "hfsv123456@gmail.com",
    "horario": "lunes a sábado de 9:00 a 19:00",
    "seccion_pedidos": "Mis pedidos",
}

POLICY_DOCS = [
    {"slug": "envios", "title": "Envíos",
     "body": "Enviamos a todo Trujillo y La Libertad. Preparamos el pedido en 1 a 2 días hábiles después "
             "del pago y la entrega toma de 1 a 3 días hábiles más. Puedes ver el estado y la fecha estimada "
             f"en la sección Mis pedidos de {STORE_INFO['web']} con tu código de pedido y correo."},
    {"slug": "cancelaciones", "title": "Cancelaciones",
     "body": "Puedes cancelar sin costo mientras el pedido esté pendiente o pagado. Si ya está en preparación, "
             "el cargo por cancelación es el 5 % del total, con un mínimo de S/ 5.00. Una vez enviado o "
             "entregado ya no se puede cancelar, pero puedes solicitar una devolución."},
    {"slug": "reembolsos", "title": "Reembolsos",
     "body": "Puedes solicitar el reembolso hasta 7 días después de la entrega, o de un pedido cancelado que ya "
             f"estaba pagado (se descuenta el cargo por cancelación, si lo hubo). El abono se realiza en {PLAZO_ABONO}, "
             "al mismo medio de pago. Cada solicitud recibe un código RF para su seguimiento."},
    {"slug": "devoluciones", "title": "Devoluciones",
     "body": "Aceptamos devoluciones de productos sin uso, en su empaque original, dentro de los 7 días posteriores "
             "a la entrega. Los productos con falla de fábrica se cambian o reembolsan sin costo. No se aceptan "
             "devoluciones de productos de higiene abiertos."},
    {"slug": "contacto", "title": "Contacto y atención humana",
     "body": "Atención humana de lunes a sábado de 9:00 a 19:00 al (044) 555-0123 o por correo a "
             f"{STORE_INFO['correo']}."},
]

_INTENT_POLICIES = {
    "track_order": ["envios"],
    "cancel_order": ["cancelaciones"],
    "check_cancellation_fee": ["cancelaciones"],
    "get_refund": ["reembolsos"],
    "track_refund": ["reembolsos"],
    "check_refund_policy": ["reembolsos", "devoluciones"],
}


def policies_for_intent(intent: str | None) -> list[dict]:
    """Políticas fijas por intención (respaldo de la recuperación semántica y base del entrenamiento)."""
    slugs = _INTENT_POLICIES.get(intent or "", [])
    by_slug = {d["slug"]: d for d in POLICY_DOCS}
    return [by_slug[s] for s in slugs]
