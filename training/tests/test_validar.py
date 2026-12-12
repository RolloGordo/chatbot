from common import validar_ejemplo

ES = ("Hola, gracias por escribirnos. Para revisar el estado de tu pedido necesito "
      "el código de pedido y el correo que usaste en la compra.")


def test_placeholder():
    assert "placeholder" in validar_ejemplo({"instruction": "x", "response": ES + " {{Order Number}}"})


def test_idioma_ingles():
    r = {"instruction": "x", "response": "Thank you for reaching out. I understand that you want to track your order and I am here to help."}
    assert "idioma" in validar_ejemplo(r)


def test_longitud():
    assert "longitud" in validar_ejemplo({"instruction": "x", "response": " ".join([ES] * 8)})


def test_dato_inventado():
    r = {"instruction": "x", "response": "Tu pedido CF-9999 está en camino y llega mañana.",
         "tool_data": {"name": "lookup_order", "ok": True, "data": {"found": True, "order": {"code": "CF-1042"}}}}
    assert "dato_inventado" in validar_ejemplo(r)


def test_fila_valida():
    r = {"instruction": "¿dónde está mi pedido?", "response": ES.replace("el código", "el código CF-1042 y"),
         "tool_data": {"data": {"order": {"code": "CF-1042"}}}}
    assert validar_ejemplo(r) == []
