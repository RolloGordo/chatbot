import pytest

from app.intents import detect


@pytest.mark.parametrize("texto,intent", [
    ("quiero que me devuelvan el dinero", "get_refund"),
    ("where is my order", "track_order"),
    ("¿dónde está mi pedido?", "track_order"),
    ("hola", "greeting"),
    ("quiero cancelar mi pedido", "cancel_order"),
    ("anula mi compra por favor", "cancel_order"),
    ("¿cuánto me cobran por cancelar?", "check_cancellation_fee"),
    ("¿cómo va mi reembolso?", "track_refund"),
    ("¿cuál es la política de devoluciones?", "check_refund_policy"),
    ("¿tienen ollas antiadherentes?", "product_search"),
    ("busco sábanas de 2 plazas", "product_search"),
])
def test_detecta(texto, intent):
    assert detect(texto).intent == intent


def test_ambiguo():
    assert detect("tengo un problema").intent is None
