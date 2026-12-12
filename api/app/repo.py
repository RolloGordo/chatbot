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


class MemoryStoreMixin:
    """Operaciones de tienda, registro y recuperación para MemoryRepo (tests y desarrollo local)."""

    products: dict
    orders: dict
    messages: list
    feedback: dict

    def ping(self) -> bool:
        return True

    def list_products(self, q: str | None = None, category: str | None = None) -> list[Product]:
        ps = self.search_products(q, limit=50) if q else list(self.products.values())
        return [copy.deepcopy(p) for p in ps if not category or p.category == category]

    def get_product(self, slug: str) -> Product | None:
        return copy.deepcopy(self.products.get(slug))

    def create_order(self, customer_name: str, email: str, items: list[tuple[str, int]]) -> Order:
        from datetime import timedelta

        from .domain import OrderItem

        its = []
        for slug, qty in items:
            p = self.products.get(slug)
            if not p or p.stock < qty:
                raise ValueError(f"producto no disponible: {slug}")
            its.append(OrderItem(p.name, qty, p.price))
        for slug, qty in items:
            self.products[slug].stock -= qty
        now = datetime.now().astimezone()
        code = f"CF-{1013 + len([o for o in self.orders if o >= 'CF-1013'])}"
        o = Order(id=str(uuid.uuid4()), code=code, customer_name=customer_name, email=email.strip().lower(),
                  status="pagado", total=sum((i.unit_price * i.qty for i in its), Decimal("0")), paid=True,
                  created_at=now, eta=(now + timedelta(days=3)).date(), items=its)
        self.orders[code] = o
        return copy.deepcopy(o)

    def create_conversation(self, user_agent: str) -> str:
        return str(uuid.uuid4())

    def log_message(self, conversation_id: str, role: str, content: str, intent: str | None = None,
                    tool: str | None = None, latency_ms: int | None = None) -> str:
        mid = str(uuid.uuid4())
        self.messages.append({"id": mid, "conversation_id": conversation_id, "role": role, "content": content,
                              "intent": intent, "tool": tool, "latency_ms": latency_ms})
        return mid

    def save_feedback(self, message_id: str, rating: int, comment: str = "") -> bool:
        if not any(m["id"] == message_id for m in self.messages):
            return False
        self.feedback[message_id] = {"rating": rating, "comment": comment}
        return True

    kb: list

    async def match_policies(self, vec, k):
        return []

    async def match_examples(self, vec, intent, k):
        return await self.examples_by_intent(intent, k)

    async def examples_by_intent(self, intent, k):
        return [e for e in getattr(self, "kb", []) if e["intent"] == intent][:k]



class MemoryRepo(MemoryStoreMixin):
    def __init__(self, products: list[Product], orders: list[Order], refunds: list[Refund]):
        self.products = {p.slug: copy.deepcopy(p) for p in products}
        self.orders = {o.code: copy.deepcopy(o) for o in orders}
        self.refunds = {r.code: copy.deepcopy(r) for r in refunds}
        self._refund_seq = itertools.count(3001)
        self.messages: list[dict] = []
        self.feedback: dict[str, dict] = {}
        self.kb: list[dict] = []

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

