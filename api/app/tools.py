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


def _cargo(fee) -> str:
    return "sin cargo" if not fee else f"con un cargo de S/ {fee:.2f}"


def _explicar_reembolso(o: Order, motivo: str) -> str:
    if motivo == "no_entregado":
        if o.status == "enviado":
            return ("El pedido está en camino y todavía no se entrega. El reembolso se puede pedir cuando llegue, "
                    "hasta 7 días después de la entrega.")
        return ("El pedido todavía no se envía, así que aún no corresponde un reembolso. Si el cliente ya no lo quiere, "
                "se puede cancelar y reembolsar el pago en un solo paso.")
    return {
        "fuera_de_plazo": "Pasaron más de 7 días desde la entrega, así que ya no corresponde un reembolso.",
        "sin_pago": "El pedido no se llegó a pagar, así que no hay dinero que devolver.",
        "ya_solicitado": "Ya existe una solicitud de reembolso para este pedido; se sigue con su código RF.",
    }.get(motivo, "")


def preview_refund(repo: Repo, code: str, email: str, now: datetime) -> ToolResult:
    o = _auth_order(repo, code, email)
    if not o:
        return ToolResult("preview_refund", True, dict(NO_ENCONTRADO))
    existentes = repo.refunds_for_order(o.id)
    if existentes:
        return ToolResult("preview_refund", True, {"found": True, "order": _order_view(o), "eligible": False,
                                                   "motivo": "ya_solicitado", "refund": _refund_view(existentes[0]),
                                                   "explicacion": _explicar_reembolso(o, "ya_solicitado")})
    ok, motivo = policies.refund_eligible(o, now)
    data = {"found": True, "order": _order_view(o), "eligible": ok, "motivo": motivo}
    if ok:
        data["amount"] = policies.refund_amount(o)
    else:
        data["explicacion"] = _explicar_reembolso(o, motivo)
        fee = policies.cancel_fee(o)
        if motivo == "no_entregado" and o.paid and fee is not None:
            data["alternativa"] = {"accion": "cancelar_y_reembolsar", "cargo_cancelacion": f"{fee:.2f}",
                                   "monto_reembolso": f"{o.total - fee:.2f}",
                                   "descripcion": f"Cancelar el pedido {o.code} {_cargo(fee)} y solicitar el reembolso de "
                                                  f"S/ {o.total - fee:.2f} al mismo medio de pago."}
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


def do_cancel_refund(repo: Repo, code: str, email: str, reason: str, now: datetime) -> ToolResult:
    """Cancela un pedido pagado que aún no se envía y solicita el reembolso del pago, con una sola confirmación."""
    c = do_cancel(repo, code, email, reason)
    if not c.ok:
        return c
    r = do_refund(repo, code, email, reason, now)
    if r.ok:
        r.data["cancelado_en_este_turno"] = True
        r.data["fee"] = c.data["fee"]
        r.data["resumen"] = (f"Se canceló el pedido {code.upper()} {_cargo(c.data['fee'])} y se registró la solicitud de "
                             f"reembolso {r.data['refund']['code']} por S/ {r.data['refund']['amount']:.2f}, que se abona en "
                             f"{policies.PLAZO_ABONO} al mismo medio de pago.")
    return r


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
