import asyncio

from app.policies import STORE_INFO
from app.salida import pulir


async def _gen(partes):
    for p in partes:
        yield p


def _juntar(partes, primer_turno):
    async def correr():
        return "".join([t async for t in pulir(_gen(partes), primer_turno)])
    return asyncio.run(correr())


def test_quita_el_saludo_despues_del_primer_turno():
    assert _juntar(["Hola, gracias por contac", "tarnos. Tu pedido ", "fue cancelado."], False) == "Tu pedido fue cancelado."
    assert _juntar(["¡Hola Luis! ", "entiendo que necesitas el reembolso."], False) == "Entiendo que necesitas el reembolso."


def test_conserva_el_saludo_en_el_primer_turno():
    assert _juntar(["Hola Luis, tu pedido ", "fue enviado."], True) == "Hola Luis, tu pedido fue enviado."


def test_reemplaza_correo_y_sitio_memorizados_aunque_lleguen_partidos():
    out = _juntar(["Escríbenos a sopor", "te@comprafa", "cil.pe o revisa comprafacil", ".pe hoy."], True)
    assert STORE_INFO["correo"] in out and STORE_INFO["web"] in out and "comprafacil.pe" not in out


def test_texto_sin_cambios_pasa_igual():
    assert _juntar(["Tu pedido ", "CF-1003 ", "fue cancelado."], False) == "Tu pedido CF-1003 fue cancelado."
