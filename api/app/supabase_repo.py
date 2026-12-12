"""Repositorio sobre Supabase (PostgREST) usando la service role key. Solo se usa en el backend."""
from __future__ import annotations

import time
from datetime import date, datetime
from decimal import Decimal

import httpx

from .domain import Order, OrderItem, Product, Refund
from .repo import MemoryRepo

ORDER_SELECT = "*,order_items(qty,unit_price,products(name))"
CACHE_PRODUCTOS_SEG = 60


def _dt(v: str | None) -> datetime | None:
    return datetime.fromisoformat(v) if v else None


def _d(v: str | None) -> date | None:
    return date.fromisoformat(v) if v else None


def _dec(v) -> Decimal | None:
    return None if v is None else Decimal(str(v)).quantize(Decimal("0.01"))


def _order(row: dict) -> Order:
    return Order(
        id=row["id"], code=row["code"], customer_name=row["customer_name"], email=row["email"],
        status=row["status"], total=_dec(row["total"]), paid=row["paid"], created_at=_dt(row["created_at"]),
        shipped_at=_dt(row.get("shipped_at")), delivered_at=_dt(row.get("delivered_at")), eta=_d(row.get("eta")),
        cancel_fee=_dec(row.get("cancel_fee")),
        items=[OrderItem(i["products"]["name"], i["qty"], _dec(i["unit_price"])) for i in row.get("order_items", [])],
    )


def _refund(row: dict) -> Refund:
    o = row["orders"]
    return Refund(id=row["id"], code=row["code"], order_id=row["order_id"], order_code=o["code"], email=o["email"],
                  amount=_dec(row["amount"]), status=row["status"], reason=row["reason"],
                  created_at=_dt(row["created_at"]), approved_at=_dt(row.get("approved_at")))


def _product(row: dict) -> Product:
    return Product(id=row["id"], slug=row["slug"], name=row["name"], description=row["description"],
                   category=row["category"], price=_dec(row["price"]), stock=row["stock"], image_url=row["image_url"])


class SupabaseRepo:
    def __init__(self, url: str, service_key: str):
        self.base = url.rstrip("/") + "/rest/v1"
        self.headers = {"apikey": service_key, "Authorization": f"Bearer {service_key}"}
        self.http = httpx.Client(base_url=self.base, headers=self.headers, timeout=15)
        self._productos: tuple[float, list[Product]] = (0.0, [])

    # -- utilidades
    def _get(self, path: str, **params) -> list[dict]:
        r = self.http.get(path, params=params)
        r.raise_for_status()
        return r.json()

    def _rpc(self, fn: str, body: dict):
        r = self.http.post(f"/rpc/{fn}", json=body)
        if r.status_code >= 400:
            raise ValueError(r.json().get("message", r.text))
        return r.json()

    def _insert(self, table: str, body: dict) -> dict:
        r = self.http.post(f"/{table}", json=body, headers={"Prefer": "return=representation"})
        r.raise_for_status()
        return r.json()[0]

    def ping(self) -> bool:
        return self.http.get("/products", params={"select": "id", "limit": 1}).status_code == 200

    # -- pedidos y reembolsos
    def get_order(self, code: str) -> Order | None:
        rows = self._get("/orders", code=f"eq.{code}", select=ORDER_SELECT)
        return _order(rows[0]) if rows else None

    def _order_by_id(self, order_id: str) -> Order:
        return _order(self._get("/orders", id=f"eq.{order_id}", select=ORDER_SELECT)[0])

    def set_order_cancelled(self, order_id: str, fee: Decimal, reason: str) -> Order:
        self._rpc("cancel_order_tx", {"p_order_id": order_id, "p_fee": str(fee), "p_reason": reason})
        return self._order_by_id(order_id)

    def create_refund(self, order_id: str, amount: Decimal, reason: str) -> Refund:
        row = self._rpc("create_refund_tx", {"p_order_id": order_id, "p_amount": str(amount), "p_reason": reason})[0]
        return self.get_refund(row["code"])

    def get_refund(self, code: str) -> Refund | None:
        rows = self._get("/refund_requests", code=f"eq.{code}", select="*,orders(code,email)")
        return _refund(rows[0]) if rows else None

    def refunds_for_order(self, order_id: str) -> list[Refund]:
        return [_refund(r) for r in self._get("/refund_requests", order_id=f"eq.{order_id}",
                                              select="*,orders(code,email)")]

    def create_order(self, customer_name: str, email: str, items: list[tuple[str, int]]) -> Order:
        code = self._rpc("create_order_tx", {"p_name": customer_name, "p_email": email,
                                             "p_items": [{"slug": s, "qty": q} for s, q in items]})
        self._productos = (0.0, [])
        return self.get_order(code)

    # -- productos (catálogo pequeño: se cachea y se busca en memoria)
    def _catalogo(self) -> list[Product]:
        t, ps = self._productos
        if time.time() - t > CACHE_PRODUCTOS_SEG or not ps:
            ps = [_product(r) for r in self._get("/products", select="*", order="category,name")]
            self._productos = (time.time(), ps)
        return ps

    def _memoria(self) -> MemoryRepo:
        return MemoryRepo(self._catalogo(), [], [])

    def search_products(self, q: str, limit: int = 5) -> list[Product]:
        return self._memoria().search_products(q, limit)

    def list_products(self, q: str | None = None, category: str | None = None) -> list[Product]:
        return self._memoria().list_products(q, category)

    def get_product(self, slug: str) -> Product | None:
        return next((p for p in self._catalogo() if p.slug == slug), None)

    # -- registro
    def create_conversation(self, user_agent: str) -> str:
        return self._insert("conversations", {"user_agent": user_agent})["id"]

    def log_message(self, conversation_id: str, role: str, content: str, intent: str | None = None,
                    tool: str | None = None, latency_ms: int | None = None) -> str:
        return self._insert("messages", {"conversation_id": conversation_id, "role": role, "content": content,
                                         "intent": intent, "tool": tool, "latency_ms": latency_ms})["id"]

    def save_feedback(self, message_id: str, rating: int, comment: str = "") -> bool:
        r = self.http.post("/feedback", params={"on_conflict": "message_id"},
                           json={"message_id": message_id, "rating": rating, "comment": comment},
                           headers={"Prefer": "resolution=merge-duplicates,return=minimal"})
        return r.status_code < 400

    # -- recuperación (pgvector)
    async def _apost(self, path: str, body: dict) -> list[dict]:
        async with httpx.AsyncClient(base_url=self.base, headers=self.headers, timeout=10) as c:
            r = await c.post(path, json=body)
        r.raise_for_status()
        return r.json()

    async def match_policies(self, vec: list[float], k: int) -> list[dict]:
        return await self._apost("/rpc/match_policies", {"query_embedding": str(vec), "match_count": k})

    async def match_examples(self, vec: list[float], intent: str | None, k: int) -> list[dict]:
        return await self._apost("/rpc/match_examples",
                                 {"query_embedding": str(vec), "filter_intent": intent, "match_count": k})

    async def examples_by_intent(self, intent: str, k: int) -> list[dict]:
        async with httpx.AsyncClient(base_url=self.base, headers=self.headers, timeout=10) as c:
            r = await c.get("/kb_examples", params={"intent": f"eq.{intent}", "select": "id,intent,instruction,response",
                                                     "limit": k})
        r.raise_for_status()
        return r.json()
