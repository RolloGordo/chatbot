"""Genera db/migrations/002_seed.sql a partir de api/app/seed_data.py (fechas relativas a now())."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "api"))

from app.policies import POLICY_DOCS  # noqa: E402
from app.seed_data import ORDERS, PRODUCTS, REFUNDS  # noqa: E402


def q(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def ago(days: int) -> str:
    return f"now() - interval '{days} days'"


def main() -> str:
    out = ["-- Generado por db/gen_seed.py. Re-ejecutable: borra y vuelve a sembrar los datos de demo.",
           "truncate feedback, messages, conversations, refund_requests, cancellations, order_items, orders, products, policies restart identity cascade;",
           "select setval('order_code_seq', 1013, false); select setval('refund_code_seq', 3001, false);"]
    price = {}
    for slug, name, cat, p, desc, stock in PRODUCTS:
        price[slug] = p
        out.append(f"insert into products (slug,name,description,category,price,stock,image_url) values "
                   f"({q(slug)},{q(name)},{q(desc)},{q(cat)},{p},{stock},{q('/productos/' + slug + '.webp')});")
    for code, email, name, status, paid, items, created, delivered, fee in ORDERS:
        total = sum(float(price[s]) * n for s, n in items)
        shipped = f"{ago(created)} + interval '2 days'" if status in ("enviado", "entregado") else "null"
        eta = f"(({ago(created)}) + interval '4 days')::date" if status != "cancelado" else "null"
        out.append(
            "insert into orders (code,customer_name,email,status,total,paid,cancel_fee,created_at,shipped_at,delivered_at,eta) values "
            f"({q(code)},{q(name)},{q(email)},{q(status)},{total:.2f},{str(paid).lower()},{fee or 'null'},"
            f"{ago(created)},{shipped},{ago(delivered) if delivered is not None else 'null'},{eta});")
        for slug, n in items:
            out.append(f"insert into order_items (order_id,product_id,qty,unit_price) select o.id,p.id,{n},p.price "
                       f"from orders o, products p where o.code={q(code)} and p.slug={q(slug)};")
        if status == "cancelado":
            out.append(f"insert into cancellations (order_id,fee,reason) select id,coalesce(cancel_fee,0),'cliente' from orders where code={q(code)};")
    for code, order_code, status, created, approved in REFUNDS:
        out.append(f"insert into refund_requests (code,order_id,amount,status,reason,created_at,approved_at) "
                   f"select {q(code)},id,total,{q(status)},'Producto no cumplió expectativas',{ago(created)},"
                   f"{ago(approved) if approved is not None else 'null'} from orders where code={q(order_code)};")
    for d in POLICY_DOCS:
        out.append(f"insert into policies (slug,title,body) values ({q(d['slug'])},{q(d['title'])},{q(d['body'])});")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    (ROOT / "db/migrations/002_seed.sql").write_text(main(), encoding="utf-8")
    print("ok")
