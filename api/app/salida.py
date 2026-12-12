"""Pulido determinista del texto que genera el modelo, aplicado mientras se transmite.

- Desde el segundo turno quita el saludo inicial («Hola, gracias por contactarnos.»): el modelo se entrenó con
  conversaciones de un turno y saluda siempre.
- Reemplaza el correo y el sitio web que el modelo memorizó de los datos de entrenamiento por los vigentes.
"""
from __future__ import annotations

import re
from collections.abc import AsyncIterator

from .policies import STORE_INFO

_COLA = 30  # caracteres retenidos para no cortar un patrón entre tokens
_ESPERA_SALUDO = 90

_REEMPLAZOS = [
    (re.compile(r"soporte@comprafacil\.pe", re.I), STORE_INFO["correo"]),
    (re.compile(r"https?://(?:www\.)?comprafacil\.pe", re.I), f"https://{STORE_INFO['web']}"),
    (re.compile(r"(?<![@\w.])(?:www\.)?comprafacil\.pe\b", re.I), STORE_INFO["web"]),
]
_SALUDO = re.compile(r"^\s*¡?\s*hola\b[^.,!?\n]{0,40}[,.!]?\s*", re.I)
_CORTESIA = re.compile(
    r"^(?:gracias por (?:contactarnos|tu mensaje|escribirnos|tu consulta|comunicarte con nosotros)[^.!\n]*[.!]\s*)", re.I)


def _reemplazar(texto: str) -> str:
    for patron, nuevo in _REEMPLAZOS:
        texto = patron.sub(nuevo, texto)
    return texto


def _sin_saludo(texto: str) -> str:
    limpio = _CORTESIA.sub("", _SALUDO.sub("", texto, count=1), count=1)
    if limpio == texto or not limpio:
        return texto
    return limpio[0].upper() + limpio[1:]


async def pulir(tokens: AsyncIterator[str], primer_turno: bool) -> AsyncIterator[str]:
    buf, inicio_listo = "", primer_turno
    async for t in tokens:
        buf += t
        if not inicio_listo:
            if len(buf) < _ESPERA_SALUDO:
                continue
            buf, inicio_listo = _sin_saludo(buf), True
        buf = _reemplazar(buf)
        if len(buf) > _COLA:
            listo, buf = buf[:-_COLA], buf[-_COLA:]
            yield listo
    if not inicio_listo:
        buf = _sin_saludo(buf)
    if buf:
        yield _reemplazar(buf)
