"""Datos de demostración (fuente única para MemoryRepo y para db/migrations/002_seed.sql)."""
from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

from .domain import Order, OrderItem, Product, Refund

D = Decimal

PRODUCTS: list[tuple[str, str, str, str, str, int]] = [
    # slug, nombre, categoría, precio, descripción, stock
    ("olla-antiadherente-24", "Olla antiadherente 24 cm", "cocina", "89.90", "Olla de aluminio forjado con recubrimiento antiadherente y tapa de vidrio templado.", 18),
    ("olla-presion-6l", "Olla a presión 6 L", "cocina", "189.90", "Olla a presión de acero inoxidable con doble válvula de seguridad.", 7),
    ("sarten-28", "Sartén antiadherente 28 cm", "cocina", "69.90", "Sartén con mango ergonómico, apta para cocinas de inducción.", 25),
    ("set-cuchillos-5", "Set de 5 cuchillos con base", "cocina", "129.90", "Cuchillos de acero inoxidable con base de madera.", 10),
    ("tabla-bambu", "Tabla de picar de bambú", "cocina", "34.90", "Tabla resistente de bambú natural, 40 x 28 cm.", 30),
    ("hervidor-electrico", "Hervidor eléctrico 1.7 L", "cocina", "99.90", "Hervidor con apagado automático y base giratoria.", 12),
    ("licuadora-600w", "Licuadora 600 W", "cocina", "159.00", "Licuadora de 5 velocidades con vaso de vidrio de 1.5 L.", 9),
    ("set-contenedores", "Set de 6 contenedores herméticos", "cocina", "59.90", "Contenedores libres de BPA para conservar alimentos.", 22),
    ("trapeador-giratorio", "Trapeador giratorio con balde", "limpieza", "79.90", "Sistema de centrifugado con pedal y dos repuestos.", 15),
    ("escoba-cerdas-suaves", "Escoba de cerdas suaves", "limpieza", "24.90", "Escoba con mango de aluminio de 1.2 m.", 40),
    ("organizador-limpieza", "Organizador de productos de limpieza", "limpieza", "45.90", "Canasta con asa y cuatro compartimentos.", 14),
    ("set-panos-microfibra", "Set de 10 paños de microfibra", "limpieza", "29.90", "Paños absorbentes que no rayan superficies.", 50),
    ("aspiradora-de-mano", "Aspiradora de mano inalámbrica", "limpieza", "219.00", "Aspiradora recargable con filtro lavable.", 6),
    ("cesto-ropa", "Cesto para ropa plegable", "limpieza", "39.90", "Cesto de tela con asas, capacidad de 60 L.", 20),
    ("juego-sabanas-2p", "Juego de sábanas 2 plazas", "dormitorio", "119.90", "Sábanas de algodón de 180 hilos, incluye dos fundas.", 16),
    ("almohada-viscoelastica", "Almohada viscoelástica", "dormitorio", "79.90", "Almohada ergonómica con funda removible.", 21),
    ("edredon-reversible", "Edredón reversible 2 plazas", "dormitorio", "199.00", "Edredón de microfibra con relleno hipoalergénico.", 8),
    ("lampara-velador", "Lámpara de velador", "dormitorio", "64.90", "Lámpara con base de cerámica y pantalla de lino.", 13),
    ("cortina-blackout", "Cortina blackout 1.40 x 2.20 m", "dormitorio", "89.00", "Cortina que bloquea la luz con ojales metálicos.", 11),
    ("espejo-redondo", "Espejo redondo 60 cm", "decoracion", "149.00", "Espejo con marco metálico dorado.", 5),
    ("set-cojines", "Set de 2 cojines decorativos", "decoracion", "54.90", "Cojines de 45 x 45 cm con funda de algodón.", 19),
    ("florero-ceramica", "Florero de cerámica", "decoracion", "39.90", "Florero artesanal hecho en Trujillo.", 17),
    ("reloj-pared", "Reloj de pared minimalista", "decoracion", "69.90", "Reloj silencioso de 30 cm de diámetro.", 9),
    ("vela-aromatica", "Vela aromática de soja", "decoracion", "29.90", "Vela de 200 g con aroma a vainilla y canela.", 35),
]

# código, correo, nombre, estado, pagado, [ (slug, cantidad) ], días desde creación,
# días desde entrega (o None), cargo por cancelación
ORDERS = [
    ("CF-1001", "demo1@comprafacil.pe", "Ana Torres", "entregado", True, [("olla-antiadherente-24", 1), ("set-cuchillos-5", 1)], 8, 3, None),
    ("CF-1002", "demo1@comprafacil.pe", "Ana Torres", "entregado", True, [("sarten-28", 1)], 18, 12, None),
    ("CF-1003", "demo2@comprafacil.pe", "Luis Rojas", "pagado", True, [("set-cuchillos-5", 1)], 1, None, None),
    ("CF-1004", "demo2@comprafacil.pe", "Luis Rojas", "pendiente", False, [("escoba-cerdas-suaves", 2)], 0, None, None),
    ("CF-1005", "demo3@comprafacil.pe", "María Quispe", "preparando", True, [("edredon-reversible", 1), ("licuadora-600w", 1)], 2, None, None),
    ("CF-1006", "demo3@comprafacil.pe", "María Quispe", "preparando", True, [("tabla-bambu", 1), ("vela-aromatica", 1)], 1, None, None),
    ("CF-1007", "demo4@comprafacil.pe", "Jorge Díaz", "enviado", True, [("aspiradora-de-mano", 1)], 4, None, None),
    ("CF-1008", "demo4@comprafacil.pe", "Jorge Díaz", "enviado", True, [("almohada-viscoelastica", 1)], 3, None, None),
    ("CF-1009", "demo5@comprafacil.pe", "Rosa Mendoza", "cancelado", True, [("juego-sabanas-2p", 1)], 6, None, "0.00"),
    ("CF-1010", "demo5@comprafacil.pe", "Rosa Mendoza", "cancelado", False, [("reloj-pared", 1)], 5, None, None),
    ("CF-1011", "demo6@comprafacil.pe", "Carlos Vega", "entregado", True, [("licuadora-600w", 1)], 9, 5, None),
    ("CF-1012", "demo6@comprafacil.pe", "Carlos Vega", "entregado", True, [("hervidor-electrico", 1)], 26, 20, None),
]

# código, pedido, estado, días desde creación, días desde aprobación (o None)
REFUNDS = [
    ("RF-2001", "CF-1011", "solicitado", 1, None),
    ("RF-2002", "CF-1012", "reembolsado", 17, 16),
]


def seed(now: datetime) -> tuple[list[Product], list[Order], list[Refund]]:
    products = [
        Product(id=f"p-{i:02d}", slug=s, name=n, description=d, category=c, price=D(p), stock=st)
        for i, (s, n, c, p, d, st) in enumerate(PRODUCTS, 1)
    ]
    by_slug = {p.slug: p for p in products}
    orders = []
    for code, email, name, status, paid, items, created, delivered, fee in ORDERS:
        its = [OrderItem(by_slug[s].name, q, by_slug[s].price) for s, q in items]
        created_at = now - timedelta(days=created)
        shipped = status in ("enviado", "entregado")
        orders.append(Order(
            id=f"o-{code}", code=code, customer_name=name, email=email, status=status,
            total=sum((i.unit_price * i.qty for i in its), D("0")), paid=paid, created_at=created_at,
            shipped_at=created_at + timedelta(days=2) if shipped else None,
            delivered_at=now - timedelta(days=delivered) if delivered is not None else None,
            eta=(created_at + timedelta(days=4)).date() if status not in ("cancelado",) else None,
            cancel_fee=D(fee) if fee else None, items=its,
        ))
    by_code = {o.code: o for o in orders}
    refunds = [
        Refund(id=f"r-{c}", code=c, order_id=by_code[oc].id, order_code=oc, email=by_code[oc].email,
               amount=by_code[oc].total, status=st, reason="Producto no cumplió expectativas",
               created_at=now - timedelta(days=cd),
               approved_at=now - timedelta(days=ad) if ad is not None else None)
        for c, oc, st, cd, ad in REFUNDS
    ]
    return products, orders, refunds
