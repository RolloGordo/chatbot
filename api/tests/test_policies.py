from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from app.domain import Order
from app import policies

LIMA = ZoneInfo("America/Lima")
NOW = datetime(2026, 12, 12, 10, 0, tzinfo=LIMA)


def _order(status, total="100.00", paid=True, delivered_days=None):
    return Order(
        id="o1", code="CF-1001", customer_name="Ana", email="a@x.pe",
        status=status, total=Decimal(total), paid=paid, created_at=NOW - timedelta(days=20),
        delivered_at=(NOW - timedelta(days=delivered_days)) if delivered_days is not None else None,
    )


def test_cancel_fee_pagado_es_cero():
    assert policies.cancel_fee(_order("pagado")) == Decimal("0.00")


def test_cancel_fee_preparando_minimo_5():
    assert policies.cancel_fee(_order("preparando", "60.00")) == Decimal("5.00")


def test_cancel_fee_preparando_5_por_ciento():
    assert policies.cancel_fee(_order("preparando", "300.00")) == Decimal("15.00")


def test_cancel_fee_enviado_no_cancelable():
    assert policies.cancel_fee(_order("enviado")) is None
    assert policies.cancel_fee(_order("cancelado")) is None


def test_refund_entregado_en_plazo():
    ok, _ = policies.refund_eligible(_order("entregado", delivered_days=3), NOW)
    assert ok is True


def test_refund_fuera_de_plazo():
    assert policies.refund_eligible(_order("entregado", delivered_days=12), NOW) == (False, "fuera_de_plazo")


def test_refund_cancelado_pagado():
    assert policies.refund_eligible(_order("cancelado", paid=True), NOW)[0] is True
    assert policies.refund_eligible(_order("cancelado", paid=False), NOW) == (False, "sin_pago")


def test_refund_amount_descuenta_cargo_de_cancelacion():
    o = _order("cancelado", "300.00")
    o.cancel_fee = Decimal("15.00")
    assert policies.refund_amount(o) == Decimal("285.00")


def test_textos_de_politicas_reflejan_reglas():
    docs = {d["slug"]: d["body"] for d in policies.POLICY_DOCS}
    assert set(docs) == {"envios", "cancelaciones", "reembolsos", "devoluciones", "contacto"}
    assert "5 %" in docs["cancelaciones"] and "S/ 5.00" in docs["cancelaciones"]
    assert "7 días" in docs["reembolsos"] and policies.PLAZO_ABONO in docs["reembolsos"]
    assert "(044) 555-0123" in docs["contacto"]


def test_politicas_por_intencion():
    assert [p["slug"] for p in policies.policies_for_intent("check_refund_policy")] == ["reembolsos", "devoluciones"]
    assert policies.policies_for_intent("greeting") == []
