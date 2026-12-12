"""Tipos de dominio de la tienda."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Any

ORDER_STATUSES = ("pendiente", "pagado", "preparando", "enviado", "entregado", "cancelado")
REFUND_STATUSES = ("solicitado", "aprobado", "rechazado", "reembolsado")


@dataclass
class OrderItem:
    name: str
    qty: int
    unit_price: Decimal


@dataclass
class Order:
    id: str
    code: str
    customer_name: str
    email: str
    status: str
    total: Decimal
    paid: bool
    created_at: datetime
    shipped_at: datetime | None = None
    delivered_at: datetime | None = None
    eta: date | None = None
    cancel_fee: Decimal | None = None
    items: list[OrderItem] = field(default_factory=list)


@dataclass
class Refund:
    id: str
    code: str
    order_id: str
    order_code: str
    email: str
    amount: Decimal
    status: str
    reason: str
    created_at: datetime
    approved_at: datetime | None = None


@dataclass
class Product:
    id: str
    slug: str
    name: str
    description: str
    category: str
    price: Decimal
    stock: int
    image_url: str = ""


@dataclass
class ToolResult:
    name: str
    ok: bool
    data: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(asdict(self))


def to_jsonable(value: Any) -> Any:
    """Convierte Decimal/fechas a tipos JSON (montos con 2 decimales)."""
    if isinstance(value, dict):
        return {k: to_jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_jsonable(v) for v in value]
    if isinstance(value, Decimal):
        return f"{value:.2f}"
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value
