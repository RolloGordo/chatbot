"""Herramientas del orquestador. Devuelven ToolResult con datos listos para el contexto del modelo."""
from __future__ import annotations

from datetime import datetime

from . import policies
from .domain import Order, Refund, ToolResult
from .repo import Repo

NO_ENCONTRADO = {"found": False}


# Explicación del estado para el modelo: evita que interprete "pagado" como "en tránsito".
ESTADO_DETALLE = {
    "pendiente": "esperando el pago; todavía no se prepara ni se envía",
    "pagado": "pago recibido; todavía no se envía (se prepara en 1 a 2 días hábiles)",
    "preparando": "en preparación en el almacén; todavía no se envía",
    "enviado": "ya salió del almacén y está en camino",
    "entregado": "ya fue entregado al cliente",
    "cancelado": "cancelado; no se enviará",
}


def _order_view(o: Order) -> dict:
    return {
        "code": o.code, "cliente": o.customer_name.split()[0], "status": o.status,
        "status_detalle": ESTADO_DETALLE.get(o.status, o.status),
        "total": o.total, "paid": o.paid, "created_at": o.created_at.date(),
        "eta": o.eta, "shipped_at": o.shipped_at.date() if o.shipped_at else None,
        "delivered_at": o.delivered_at.date() if o.delivered_at else None,
        "cancel_fee": o.cancel_fee,
        "items": [{"name": i.name, "qty": i.qty} for i in o.items],
    }


def _refund_view(r: Refund) -> dict:
    return {"code": r.code, "order_code": r.order_code, "amount": r.amount, "status": r.status,
            "created_at": r.created_at.date(), "plazo_abono": policies.PLAZO_ABONO}


def _auth_order(repo: Repo, code: str, email: str) -> Order | None:
    o = repo.get_order(code)
    if o and o.email.strip().lower() == (email or "").strip().lower():
        return o
    return None


def lookup_order(repo: Repo, code: str, email: str) -> ToolResult:
    o = _auth_order(repo, code, email)
    if not o:
        return ToolResult("lookup_order", True, dict(NO_ENCONTRADO))
    data = {"found": True, "order": _order_view(o)}
    fee = policies.cancel_fee(o)
    data["cancelable"] = fee is not None
    if fee is not None:
        data["fee"] = fee
    return ToolResult("lookup_order", True, data)


def preview_cancel(repo: Repo, code: str, email: str) -> ToolResult:
    o = _auth_order(repo, code, email)
    if not o:
        return ToolResult("preview_cancel", True, dict(NO_ENCONTRADO))
    fee = policies.cancel_fee(o)
    data = {"found": True, "order": _order_view(o), "cancelable": fee is not None}
    if fee is None:
        data["motivo"] = "ya_cancelado" if o.status == "cancelado" else "no_cancelable"
    else:
        data["fee"] = fee
    return ToolResult("preview_cancel", True, data)


def do_cancel(repo: Repo, code: str, email: str, reason: str) -> ToolResult:
    o = _auth_order(repo, code, email)
    if not o:
        return ToolResult("do_cancel", False, {"found": False, "motivo": "no_encontrado"})
    fee = policies.cancel_fee(o)
    if fee is None:
        return ToolResult("do_cancel", False, {"found": True, "order": _order_view(o), "motivo": "no_cancelable"})
    o = repo.set_order_cancelled(o.id, fee, reason)
    reembolso = {"posible": o.paid}
    if o.paid:
        reembolso |= {"monto": policies.refund_amount(o),
                      "como": "el cliente debe solicitarlo (por este chat o atención humana)"}
    return ToolResult("do_cancel", True, {"found": True, "cancelled": True, "order": _order_view(o), "fee": fee,
                                          "reembolso": reembolso})


def preview_refund(repo: Repo, code: str, email: str, now: datetime) -> ToolResult:
    o = _auth_order(repo, code, email)
    if not o:
        return ToolResult("preview_refund", True, dict(NO_ENCONTRADO))
    existentes = repo.refunds_for_order(o.id)
    if existentes:
        return ToolResult("preview_refund", True, {"found": True, "order": _order_view(o), "eligible": False,
                                                   "motivo": "ya_solicitado", "refund": _refund_view(existentes[0])})
    ok, motivo = policies.refund_eligible(o, now)
    data = {"found": True, "order": _order_view(o), "eligible": ok, "motivo": motivo}
    if ok:
        data["amount"] = policies.refund_amount(o)
    return ToolResult("preview_refund", True, data)


def do_refund(repo: Repo, code: str, email: str, reason: str, now: datetime) -> ToolResult:
    prev = preview_refund(repo, code, email, now)
    if not prev.data.get("found"):
        return ToolResult("do_refund", False, {"found": False, "motivo": "no_encontrado"})
    if not prev.data["eligible"]:
        return ToolResult("do_refund", False, prev.data)
    o = _auth_order(repo, code, email)
    r = repo.create_refund(o.id, policies.refund_amount(o), reason)
    return ToolResult("do_refund", True, {"found": True, "order": _order_view(o), "refund": _refund_view(r)})


def refund_code_for_order(repo: Repo, code: str, email: str) -> str | None:
    """Código del reembolso de un pedido, si el correo coincide y ya se solicitó."""
    o = _auth_order(repo, code, email)
    existentes = repo.refunds_for_order(o.id) if o else []
    return existentes[0].code if existentes else None


def lookup_refund(repo: Repo, refund_code: str, email: str) -> ToolResult:
    r = repo.get_refund(refund_code)
    if not r or r.email.strip().lower() != (email or "").strip().lower():
        return ToolResult("lookup_refund", True, dict(NO_ENCONTRADO))
    return ToolResult("lookup_refund", True, {"found": True, "refund": _refund_view(r)})


def find_products(repo: Repo, q: str) -> ToolResult:
    ps = repo.search_products(q, limit=5)
    return ToolResult("find_products", True, {"query": q, "products": [
        {"name": p.name, "slug": p.slug, "price": p.price, "category": p.category, "en_stock": p.stock > 0}
        for p in ps]})
