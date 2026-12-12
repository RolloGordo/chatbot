import importlib
import random

trad = importlib.import_module("02_traducir_modal")


def _row(instruction, intent="cancel_order"):
    return {"id": "x", "intent": intent, "instruction": instruction, "response": "r"}


def test_reemplaza_codigo_y_no_lo_pide():
    f = trad.preparar_fila(_row("cancel order {{Order Number}} please"), random.Random(1))
    assert "{{" not in f["instruction"]
    code = f["codigo"]
    assert code in f["instruction"] and code.startswith("CF-")
    assert code not in {f"CF-{n}" for n in range(1001, 1013)}
    assert "código de pedido" not in f["context_block"]
    assert "correo" in f["context_block"]


def test_sin_codigo_pide_ambos():
    f = trad.preparar_fila(_row("i want to cancel my order"), random.Random(1))
    assert f["codigo"] is None
    assert "código de pedido" in f["context_block"] and "correo" in f["context_block"]


def test_codigos_variados():
    rng = random.Random(42)
    codes = {trad.preparar_fila(_row("track {{Order Number}}", "track_order"), rng)["codigo"] for _ in range(50)}
    assert len(codes) > 40


def test_moneda_y_monto():
    f = trad.preparar_fila(_row("refund of {{Currency Symbol}}{{Refund Amount}}", "get_refund"), random.Random(3))
    assert "S/" in f["instruction"] and "{{" not in f["instruction"]
