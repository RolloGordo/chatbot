import importlib

ev = importlib.import_module("06_evaluar")


def test_agregar_metricas():
    filas = [{"rougeL": 0.2, "lat": 1.0}, {"rougeL": 0.4, "lat": 2.0}, {"rougeL": 0.6, "lat": 3.0}, {"rougeL": 0.8, "lat": 10.0}]
    r = ev.agregar(filas, ["rougeL", "lat"])
    assert r["rougeL"] == 0.5 and r["lat"] == 4.0
    assert r["lat_p50"] == 2.5 and r["lat_p95"] == 8.95


def test_quitar_y_poner_ejemplos():
    sistema = "Eres Fácil.\n\n### Políticas\n**X**: y\n\n### Ejemplos de referencia (estilo, no datos)\nCliente: a\nRespuesta: b"
    assert "### Ejemplos" not in ev.sin_ejemplos(sistema)
    assert ev.sin_ejemplos(sistema).endswith("**X**: y")
    con = ev.con_ejemplos("Eres Fácil.", [{"instruction": "q", "response": "r"}])
    assert "Cliente: q" in con


def test_datos_correctos():
    tool = {"name": "lookup_order", "data": {"found": True, "order": {"code": "CF-1234", "status": "enviado"}}}
    assert ev.usa_datos_correctos("Tu pedido CF-1234 ya fue enviado y llega pronto.", tool) is True
    assert ev.usa_datos_correctos("Tu pedido CF-1234 fue entregado.", tool) is False
    assert ev.usa_datos_correctos("No encontramos el pedido.", {"name": "lookup_order", "data": {"found": False}}) is True
