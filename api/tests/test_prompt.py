from app.prompt import SYSTEM_PROMPT, build_context_block, build_messages


def test_contexto_vacio():
    assert build_context_block(tool_result=None, policies=[], examples=[]) == ""


def test_contexto_pide_correo():
    assert "correo" in build_context_block(None, [], [], need=["email"]).lower()


def test_contexto_orden_de_secciones():
    block = build_context_block(
        {"name": "lookup_order", "ok": True, "data": {"found": True}},
        [{"title": "Reembolsos", "body": "7 días"}],
        [{"instruction": "¿dónde está?", "response": "Te ayudo"}],
        need=["order_code"], awaiting_confirmation=True,
    )
    idx = [block.index(s) for s in (
        "### Datos del sistema", "### Datos que faltan",
        "### Acción pendiente de confirmación", "### Políticas",
        "### Ejemplos de referencia")]
    assert idx == sorted(idx)


def test_historial_recortado():
    hist = [{"role": "user" if i % 2 == 0 else "assistant", "content": f"m{i}"} for i in range(10)]
    msgs = build_messages("ctx", hist, "hola")
    assert len(msgs) == 8
    assert msgs[0]["role"] == "system" and msgs[0]["content"].startswith(SYSTEM_PROMPT)
    assert msgs[-1] == {"role": "user", "content": "hola"}


def test_prompt_tipico_bajo_3000_tokens():
    block = build_context_block(
        {"name": "lookup_order", "ok": True, "data": {"found": True, "order": {
            "code": "CF-1001", "status": "enviado", "total": "120.00",
            "items": [{"name": "Olla antiadherente 24 cm", "qty": 1}] * 3}}},
        [{"title": "Envíos", "body": "x" * 600}, {"title": "Reembolsos", "body": "y" * 600}],
        [{"instruction": "q" * 150, "response": "r" * 500}] * 2,
    )
    msgs = build_messages(block, [{"role": "user", "content": "z" * 200}] * 6, "¿dónde está mi pedido?")
    chars = sum(len(m["content"]) for m in msgs)
    assert chars / 3.5 < 3000
