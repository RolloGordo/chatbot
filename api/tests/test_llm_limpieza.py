import asyncio

from app.llm import sin_etiquetas_iniciales


async def _gen(partes):
    for p in partes:
        yield p


def _juntar(partes):
    async def correr():
        return "".join([t async for t in sin_etiquetas_iniciales(_gen(partes))])
    return asyncio.run(correr())


def test_quita_bloque_think_vacio_partido_en_tokens():
    assert _juntar(["<th", "ink>\n\n</th", "ink>\n\n", "Hola, ", "tu pedido"]) == "Hola, tu pedido"


def test_quita_etiqueta_tool_call_suelta():
    assert _juntar(["</tool_call>", "\n\n</tool_call>\n\nHola"]) == "Hola"


def test_no_toca_texto_normal_ni_etiquetas_en_medio():
    assert _juntar(["Hola, ", "usa <think> aquí"]) == "Hola, usa <think> aquí"


def test_respuesta_solo_con_etiquetas_queda_vacia():
    assert _juntar(["<think>", "</think>"]) == ""
