import pytest

from app import slots


@pytest.mark.parametrize("texto,esperado", [
    ("cf1042", "CF-1042"), ("CF 1042", "CF-1042"), ("pedido 1042", "CF-1042"), ("#1042", "CF-1042"),
    ("mi orden es CF-001042", "CF-001042"), ("es el cf-1042, gracias", "CF-1042"),
])
def test_codigo_pedido(texto, esperado):
    assert slots.extract_order_code(texto) == esperado


@pytest.mark.parametrize("texto", ["tengo 2 ollas", "compré 3 cosas por 150 soles", "hola"])
def test_sin_codigo(texto):
    assert slots.extract_order_code(texto) is None


def test_codigo_reembolso():
    assert slots.extract_refund_code("mi reembolso rf 2001") == "RF-2001"
    assert slots.extract_refund_code("RF-3005 por favor") == "RF-3005"
    assert slots.extract_order_code("RF-3005") is None


def test_correo():
    assert slots.extract_email("es Demo1@ComprafAcil.pe, gracias") == "demo1@comprafacil.pe"
    assert slots.extract_email("sin correo") is None


@pytest.mark.parametrize("t", ["sí", "si", "dale", "confirmo", "ok, hazlo", "Sí, por favor", "de acuerdo", "si porfa"])
def test_afirmativo(t):
    assert slots.is_affirmative(t)


@pytest.mark.parametrize("t", ["no", "mejor no", "¿cuánto cuesta?", "¿y cuánto me cobran?", "si llega mañana está bien?"])
def test_no_afirmativo(t):
    assert not slots.is_affirmative(t)


def test_negativo():
    assert slots.is_negative("mejor no") and slots.is_negative("no, gracias") and not slots.is_negative("sí")
