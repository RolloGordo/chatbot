from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from app import tools
from app.repo import MemoryRepo
from app.seed_data import seed

NOW = datetime(2026, 12, 12, 10, 0, tzinfo=ZoneInfo("America/Lima"))


@pytest.fixture
def repo():
    return MemoryRepo(*seed(NOW))


def test_lookup_ok(repo):
    r = tools.lookup_order(repo, "CF-1007", "DEMO4@comprafacil.pe ")
    assert r.ok and r.data["found"] is True
    assert r.data["order"]["status"] == "enviado"
    assert "email" not in r.data["order"]


def test_correo_incorrecto_igual_a_no_encontrado(repo):
    malo = tools.lookup_order(repo, "CF-1001", "otro@x.com")
    inexistente = tools.lookup_order(repo, "CF-9999", "demo1@comprafacil.pe")
    assert malo.data == {"found": False} == inexistente.data
    assert malo.to_dict() == {**inexistente.to_dict()}


def test_preview_cancel_con_cargo(repo):
    r = tools.preview_cancel(repo, "CF-1005", "demo3@comprafacil.pe")
    assert r.data["cancelable"] is True and r.to_dict()["data"]["fee"] == "17.90"


def test_do_cancel_no_cancelable(repo):
    r = tools.do_cancel(repo, "CF-1007", "demo4@comprafacil.pe", "cliente")
    assert r.ok is False and r.data["motivo"] == "no_cancelable"
    assert repo.get_order("CF-1007").status == "enviado"


def test_do_cancel_ok(repo):
    r = tools.do_cancel(repo, "CF-1003", "demo2@comprafacil.pe", "cliente")
    assert r.ok and r.data["order"]["status"] == "cancelado"
    assert r.to_dict()["data"]["reembolso"] == {"posible": True, "monto": "129.90",
                                               "como": "el cliente debe solicitarlo (por este chat o atención humana)"}
    assert repo.get_order("CF-1003").status == "cancelado"


def test_preview_refund_fuera_de_plazo(repo):
    r = tools.preview_refund(repo, "CF-1002", "demo1@comprafacil.pe", NOW)
    assert r.data["eligible"] is False and r.data["motivo"] == "fuera_de_plazo"


def test_do_refund_dos_veces(repo):
    a = tools.do_refund(repo, "CF-1001", "demo1@comprafacil.pe", "cliente", NOW)
    assert a.ok and a.data["refund"]["status"] == "solicitado"
    assert a.data["refund"]["code"].startswith("RF-")
    b = tools.do_refund(repo, "CF-1001", "demo1@comprafacil.pe", "cliente", NOW)
    assert b.ok is False and b.data["motivo"] == "ya_solicitado"


def test_lookup_refund(repo):
    r = tools.lookup_refund(repo, "RF-2001", "demo6@comprafacil.pe")
    assert r.data["found"] and r.data["refund"]["order_code"] == "CF-1011"
    assert tools.lookup_refund(repo, "RF-2001", "demo1@comprafacil.pe").data == {"found": False}


def test_find_products(repo):
    r = tools.find_products(repo, "olla")
    assert r.ok and r.data["products"] and all("olla" in p["name"].lower() for p in r.data["products"])


def test_seed_cubre_todos_los_estados(repo):
    from app.domain import ORDER_STATUSES
    assert {o.status for o in repo.orders.values()} == set(ORDER_STATUSES)


def test_busqueda_ignora_palabras_vacias(repo):
    nombres = [p["name"] for p in tools.find_products(repo, "algo para limpiar el piso").data["products"]]
    assert nombres and not any("Olla" in n or "Sartén" in n for n in nombres)


def test_el_pedido_trae_el_estado_explicado(repo):
    o = tools.lookup_order(repo, "CF-1003", "demo2@comprafacil.pe").data["order"]
    assert o["status"] == "pagado" and "todavía no se envía" in o["status_detalle"]
    o = tools.lookup_order(repo, "CF-1007", "demo4@comprafacil.pe").data["order"]
    assert o["status"] == "enviado" and "en camino" in o["status_detalle"]


def test_reembolso_de_pedido_no_enviado_propone_cancelar_y_reembolsar(repo):
    d = tools.preview_refund(repo, "CF-1003", "demo2@comprafacil.pe", NOW).data
    assert d["eligible"] is False and d["motivo"] == "no_entregado"
    assert "todavía no" in d["explicacion"]
    alt = d["alternativa"]
    assert {k: alt[k] for k in ("accion", "cargo_cancelacion", "monto_reembolso")} == {
        "accion": "cancelar_y_reembolsar", "cargo_cancelacion": "0.00", "monto_reembolso": "129.90"}
    assert alt["descripcion"] == "Cancelar el pedido CF-1003 sin cargo y solicitar el reembolso de S/ 129.90 al mismo medio de pago."


def test_reembolso_de_pedido_en_camino_explica_que_espere(repo):
    d = tools.preview_refund(repo, "CF-1007", "demo4@comprafacil.pe", NOW).data
    assert d["eligible"] is False and "alternativa" not in d and "entrega" in d["explicacion"]


def test_cancelar_y_reembolsar_en_un_paso(repo):
    r = tools.do_cancel_refund(repo, "CF-1005", "demo3@comprafacil.pe", "cliente", NOW)
    assert r.ok and r.data["order"]["status"] == "cancelado" and r.data["refund"]["code"].startswith("RF-")
    assert r.data["refund"]["amount"] == r.data["order"]["total"] - r.data["order"]["cancel_fee"]
    assert r.data["cancelado_en_este_turno"] is True
    assert r.data["resumen"].startswith("Se canceló el pedido CF-1005 con un cargo de S/ ") and r.data["refund"]["code"] in r.data["resumen"]
