import importlib
from collections import Counter

from common import validar_ejemplo

sint = importlib.import_module("03_sinteticos_modal")


def test_cantidades_por_intencion():
    esc = sint.generar_escenarios(seed=42)
    c = Counter(e["intent"] for e in esc)
    for intent in ("track_order", "cancel_order", "check_cancellation_fee",
                   "get_refund", "track_refund", "check_refund_policy"):
        assert c[intent] == 60
    assert c["product_search"] == 40


def test_reproducible():
    a = [e["tool_result"] for e in sint.generar_escenarios(seed=42)]
    b = [e["tool_result"] for e in sint.generar_escenarios(seed=42)]
    assert a == b


def test_confirmaciones_coherentes():
    for e in sint.generar_escenarios(seed=42):
        tr = e["tool_result"]
        if e["awaiting_confirmation"]:
            assert tr["name"] in ("preview_cancel", "preview_refund")
            assert tr["data"].get("cancelable") or tr["data"].get("eligible")
        if e["tipo"] == "ejecutar":
            assert tr["name"] in ("do_cancel", "do_refund")
            assert e["confirmacion_usuario"]


def test_cobertura_de_casos():
    tipos = {(e["intent"], e["caso"]) for e in sint.generar_escenarios(seed=42)}
    for caso in [("track_order", "no_encontrado"), ("cancel_order", "no_cancelable"),
                 ("cancel_order", "ejecutado"), ("get_refund", "fuera_de_plazo"),
                 ("get_refund", "ya_solicitado"), ("get_refund", "ejecutado"),
                 ("track_refund", "encontrado"), ("product_search", "sin_resultados")]:
        assert caso in tipos


def test_monto_inventado():
    r = {"instruction": "x", "response": "Tu reembolso de S/ 120.50 se abonará pronto, gracias por tu paciencia con el pedido.",
         "tool_data": {"data": {"refund": {"amount": "99.90"}}}}
    assert "monto_inventado" in validar_ejemplo(r)
    r["response"] = r["response"].replace("120.50", "99.90")
    assert "monto_inventado" not in validar_ejemplo(r)


def test_ejecutar_trae_preview_previo():
    for e in sint.generar_escenarios(seed=42):
        if e["tipo"] == "ejecutar":
            assert e["preview_result"]["name"] in ("preview_cancel", "preview_refund")
            d = e["preview_result"]["data"]
            assert d.get("cancelable") or d.get("eligible")


def test_confirmacion_no_dice_que_ya_se_hizo():
    e = next(x for x in sint.generar_escenarios(seed=42) if x["tipo"] == "ejecutar")
    out = {"user": f"quiero cancelar {e['codigo']} {e['email']}", "confirmacion": "He solicitado la cancelación. ¿Confirmas con sí?",
           "response": "Listo, tu pedido fue cancelado."}
    assert "confirmacion_prematura" in sint._valido(e, out)


def test_correos_sin_tildes():
    import re
    for e in sint.generar_escenarios(seed=42):
        if e["email"]:
            assert re.fullmatch(r"[a-z0-9.]+@[a-z.]+", e["email"]), e["email"]
