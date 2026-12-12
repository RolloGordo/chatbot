"""Utilidades compartidas por los scripts de datos y entrenamiento."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "api"))

DATA_DIR = Path(__file__).resolve().parent / "data"
RESULTS_DIR = Path(__file__).resolve().parent / "results"

from app.intents import REQUIRED_SLOTS as NEED_BY_INTENT  # noqa: E402
from app.intents import SCOPE_INTENTS  # noqa: E402

INTENCIONES_ALCANCE = set(SCOPE_INTENTS)


def read_jsonl(path: str | Path) -> list[dict]:
    with Path(path).open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: str | Path, rows: list[dict]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------- validación
import re as _re

_ES_STOP = set("""de la que el en y a los se del las un por con no una su para es al lo como
más pero sus le ya o este sí porque esta entre cuando muy sin sobre también me hasta hay donde
quien desde todo nos durante todos uno les ni contra otros ese eso ante ellos e esto mí antes
algunos qué unos yo otro otras otra él tanto esa estos mucho quienes nada muchos cual poco
ella estar estas algunas algo nosotros mi mis tú te ti tu tus ellas nosotras vosotros os
puedes puedo tienes tengo está están estamos fue ser hacer aquí gracias tu pedido""".split())
_WORD = _re.compile(r"[a-záéíóúñü]+")
_CF = _re.compile(r"\bCF-\d{4,6}\b")
_MONTO = _re.compile(r"S/\s?(\d+(?:[.,]\d{1,2})?)")
MONTOS_DE_POLITICA = {"5.00", "5"}
MAX_PALABRAS = 180


def proporcion_es(text: str) -> float:
    words = _WORD.findall(text.lower())
    return sum(w in _ES_STOP for w in words) / len(words) if words else 0.0


def validar_ejemplo(row: dict) -> list[str]:
    """Devuelve la lista de problemas de un ejemplo traducido o sintético ([] si es válido)."""
    problemas = []
    resp = row.get("response", "")
    texto = resp + " " + row.get("instruction", "")
    if "{{" in texto or "}}" in texto:
        problemas.append("placeholder")
    if proporcion_es(resp) < 0.15:
        problemas.append("idioma")
    if len(resp.split()) > MAX_PALABRAS:
        problemas.append("longitud")
    if "tool_data" in row:
        permitido = json.dumps(row["tool_data"], ensure_ascii=False) + " " + row.get("instruction", "")
        if any(code not in permitido for code in _CF.findall(resp)):
            problemas.append("dato_inventado")
        for m in _MONTO.findall(resp):
            monto = m.replace(",", ".")
            if monto not in MONTOS_DE_POLITICA and monto not in permitido and f"{float(monto):.2f}" not in permitido:
                problemas.append("monto_inventado")
                break
    return problemas
