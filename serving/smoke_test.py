"""Prueba de humo del servidor del modelo.

Uso: python serving/smoke_test.py <BASE_URL> <API_KEY>
Falla si una respuesta está vacía, no está en español o tarda más de lo permitido (90 s en frío, 15 s en caliente).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import httpx

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "api"), str(Path(__file__).resolve().parents[1] / "training")]
from app.prompt import build_context_block, build_messages  # noqa: E402
from common import proporcion_es  # noqa: E402

CONSULTAS = [
    ("¿Dónde está mi pedido CF-1007? Mi correo es demo4@comprafacil.pe",
     {"name": "lookup_order", "ok": True, "data": {"found": True, "order": {
         "code": "CF-1007", "cliente": "Jorge", "status": "enviado", "total": "219.00", "eta": "2026-12-12"}}}),
    ("¿Cuál es su política de devoluciones?", None),
    ("hola, quiero cancelar un pedido", None),
]


def main(url: str, key: str) -> int:
    url = url.rstrip("/")
    fallos = 0
    with httpx.Client(timeout=120) as c:
        for i, (msg, tr) in enumerate(CONSULTAS):
            ctx = build_context_block(tr, [], [], need=[] if tr or i == 1 else ["order_code", "email"])
            t0 = time.time()
            r = c.post(f"{url}/v1/chat/completions", headers={"Authorization": f"Bearer {key}"},
                       json={"model": "comprafacil-qwen3-4b", "messages": build_messages(ctx, [], msg),
                             "temperature": 0.3, "top_p": 0.9, "max_tokens": 320})
            seg = time.time() - t0
            texto = r.json()["choices"][0]["message"]["content"] if r.status_code == 200 else ""
            limite = 90 if i == 0 else 15
            ok = bool(texto.strip()) and proporcion_es(texto) >= 0.15 and seg <= limite
            fallos += not ok
            print(f"[{'OK' if ok else 'FALLA'}] {seg:5.1f}s  {msg}\n   -> {texto[:300]}\n")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
