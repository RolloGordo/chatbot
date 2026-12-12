"""Acceso a datos: interfaz común, implementación en memoria (tests) y Supabase (producción)."""
from __future__ import annotations

import copy
import itertools
import unicodedata
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Protocol

from .domain import Order, Product, Refund


STOPWORDS = {"algo", "para", "con", "los", "las", "del", "una", "uno", "unos", "unas", "que", "tienen", "tienes",
             "busco", "quiero", "necesito", "hay", "venden", "productos", "producto", "cosas", "mi", "mis"}
SINONIMOS = {"limpiar": "limpieza", "piso": "trapeador", "comida": "alimentos", "sala": "decoracion",
             "decorar": "decoracion", "dormir": "dormitorio", "cama": "dormitorio"}


def palabras_clave(q: str) -> list[str]:
    ws = [w for w in normalizar(q).split() if len(w) > 2 and w not in STOPWORDS]
    return [SINONIMOS.get(w, w) for w in ws]


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


class Repo(Protocol):
    def get_order(self, code: str) -> Order | None: ...
    def set_order_cancelled(self, order_id: str, fee: Decimal, reason: str) -> Order: ...
    def create_refund(self, order_id: str, amount: Decimal, reason: str) -> Refund: ...
    def get_refund(self, code: str) -> Refund | None: ...
    def refunds_for_order(self, order_id: str) -> list[Refund]: ...
    def search_products(self, q: str, limit: int = 5) -> list[Product]: ...


class MemoryRepo:
    def __init__(self, products: list[Product], orders: list[Order], refunds: list[Refund]):
        self.products = {p.slug: copy.deepcopy(p) for p in products}
        self.orders = {o.code: copy.deepcopy(o) for o in orders}
        self.refunds = {r.code: copy.deepcopy(r) for r in refunds}
        self._refund_seq = itertools.count(3001)
        self.messages: list[dict] = []
        self.feedback: dict[str, dict] = {}

    def _order_by_id(self, order_id: str) -> Order:
        return next(o for o in self.orders.values() if o.id == order_id)

    def get_order(self, code: str) -> Order | None:
        return copy.deepcopy(self.orders.get(code))

    def set_order_cancelled(self, order_id: str, fee: Decimal, reason: str) -> Order:
        o = self._order_by_id(order_id)
        o.status, o.cancel_fee, o.eta = "cancelado", fee, None
        return copy.deepcopy(o)

    def create_refund(self, order_id: str, amount: Decimal, reason: str) -> Refund:
        o = self._order_by_id(order_id)
        r = Refund(id=str(uuid.uuid4()), code=f"RF-{next(self._refund_seq)}", order_id=o.id,
                   order_code=o.code, email=o.email, amount=amount, status="solicitado",
                   reason=reason, created_at=datetime.now().astimezone())
        self.refunds[r.code] = r
        return copy.deepcopy(r)

    def get_refund(self, code: str) -> Refund | None:
        return copy.deepcopy(self.refunds.get(code))

    def refunds_for_order(self, order_id: str) -> list[Refund]:
        return [copy.deepcopy(r) for r in self.refunds.values() if r.order_id == order_id]

    def search_products(self, q: str, limit: int = 5) -> list[Product]:
        palabras = palabras_clave(q)
        def puntaje(p: Product) -> int:
            texto = normalizar(f"{p.name} {p.category} {p.description}")
            return sum(w.rstrip("s") in texto for w in palabras)
        hits = sorted((p for p in self.products.values() if puntaje(p) > 0), key=lambda p: -puntaje(p))
        return [copy.deepcopy(p) for p in hits[:limit]]
