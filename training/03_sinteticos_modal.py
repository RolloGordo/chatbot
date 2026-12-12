"""Diálogos sintéticos anclados a resultados reales de las herramientas del backend.

Los escenarios se construyen en local ejecutando api/app/tools.py sobre pedidos aleatorios, de modo que
cada "Datos del sistema" respeta las reglas de negocio. Luego un modelo grande (Modal + vLLM) redacta el
mensaje del cliente y la respuesta ideal usando SOLO esos datos.

Uso:  PYTHONUTF8=1 modal run training/03_sinteticos_modal.py [--limite 20]
Salida: training/data/sinteticos.jsonl (formato chat), training/results/descartes_sinteticos.json
"""
from __future__ import annotations

import json
import random
import re
import sys
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "training"))
sys.path.insert(0, str(ROOT / "api"))

from app import tools  # noqa: E402
from app.domain import Order, OrderItem, Refund  # noqa: E402
from app.policies import POLICY_DOCS, policies_for_intent  # noqa: E402
from app.prompt import build_context_block, build_messages  # noqa: E402
from app.repo import MemoryRepo  # noqa: E402
from app.seed_data import seed  # noqa: E402
from vllm_batch import Generador, app, parsear_json  # noqa: E402,F401

NOW = datetime(2026, 12, 12, 11, 0, tzinfo=ZoneInfo("America/Lima"))
NOMBRES = [("Ana", "Torres"), ("Luis", "Rojas"), ("Rosa", "Mendoza"), ("Jorge", "Díaz"), ("Carmen", "Vargas"),
           ("Diego", "Castillo"), ("Lucía", "Flores"), ("Martín", "Salazar"), ("Patricia", "Ramos"),
           ("Óscar", "Paredes"), ("Valeria", "Chávez"), ("Renzo", "Gutiérrez")]
DOMINIOS = ["gmail.com", "hotmail.com", "outlook.com", "yahoo.es"]
AFIRMATIVOS = ["sí", "si, confirmo", "dale", "sí, por favor", "ok, hazlo", "confirmo", "sí, cancélalo",
               "sí, adelante", "de acuerdo", "si porfa"]
SIN_RESULTADOS = ["televisor", "zapatillas", "laptop", "bicicleta", "celular", "perfume", "juguetes", "ropa de niño"]
BUSQUEDAS = ["olla", "sartén", "cuchillos", "licuadora", "algo para limpiar el piso", "sábanas", "almohada",
             "cortinas", "espejo", "velas", "cojines", "contenedores para comida", "hervidor", "aspiradora",
             "algo para decorar la sala", "productos de cocina", "lámpara", "escoba"]

_PRODUCTS = seed(NOW)[0]


def _cliente(rng):
    n, a = rng.choice(NOMBRES)
    email = f"{n.lower().replace('ó', 'o').replace('í', 'i')}.{a.lower().replace('í', 'i').replace('á', 'a')}{rng.randint(1, 99)}@{rng.choice(DOMINIOS)}"
    return f"{n} {a}", email


def _orden(rng, status: str, delivered_days: int | None = None, paid: bool = True,
           cancel_fee: Decimal | None = None) -> Order:
    nombre, email = _cliente(rng)
    items = [OrderItem(p.name, rng.randint(1, 2), p.price) for p in rng.sample(_PRODUCTS, rng.randint(1, 3))]
    created = NOW - timedelta(days=rng.randint(1, 4) + (delivered_days or 0))
    return Order(
        id=f"o{rng.randint(1, 10**9)}", code=f"CF-{rng.randint(1013, 9999)}", customer_name=nombre, email=email,
        status=status, total=sum((i.unit_price * i.qty for i in items), Decimal("0")), paid=paid,
        created_at=created,
        shipped_at=created + timedelta(days=2) if status in ("enviado", "entregado") else None,
        delivered_at=NOW - timedelta(days=delivered_days) if status == "entregado" else None,
        eta=(created + timedelta(days=4)).date() if status != "cancelado" else None,
        cancel_fee=cancel_fee, items=items,
    )


def _repo(order: Order, refunds: list[Refund] | None = None) -> MemoryRepo:
    return MemoryRepo(_PRODUCTS, [order], refunds or [])


def _refund(rng, order: Order, status: str) -> Refund:
    return Refund(id=f"r{rng.randint(1, 10**9)}", code=f"RF-{rng.randint(3001, 9999)}", order_id=order.id,
                  order_code=order.code, email=order.email, amount=order.total, status=status,
                  reason="cliente", created_at=NOW - timedelta(days=rng.randint(1, 6)),
                  approved_at=NOW - timedelta(days=1) if status in ("aprobado", "reembolsado") else None)


def _esc(intent, caso, tipo, tr, order=None, email=None, refund_code=None, awaiting=False, confirm=None, prev=None):
    return {"intent": intent, "caso": caso, "tipo": tipo, "tool_result": tr.to_dict() if tr else None,
            "preview_result": prev.to_dict() if prev else None,
            "codigo": order.code if order else None, "email": email or (order.email if order else None),
            "refund_code": refund_code, "awaiting_confirmation": awaiting, "confirmacion_usuario": confirm}


def _repartir(rng, n: int, casos: list[tuple[str, int]]) -> list[str]:
    out = [c for c, k in casos for _ in range(k)]
    assert len(out) == n, (n, len(out))
    rng.shuffle(out)
    return out


def generar_escenarios(seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    esc: list[dict] = []
    estados = ["pendiente", "pagado", "preparando", "enviado", "entregado", "cancelado"]

    # Seguimiento de pedido
    for caso in _repartir(rng, 60, [("encontrado", 50), ("no_encontrado", 10)]):
        o = _orden(rng, rng.choice(estados), delivered_days=rng.randint(1, 15))
        email = o.email if caso == "encontrado" else _cliente(rng)[1]
        esc.append(_esc("track_order", caso, "consulta", tools.lookup_order(_repo(o), o.code, email), o, email))

    # Cancelación
    for caso in _repartir(rng, 60, [("cancelable", 18), ("no_cancelable", 14), ("ya_cancelado", 4),
                                    ("no_encontrado", 6), ("ejecutado", 18)]):
        if caso in ("cancelable", "ejecutado"):
            o = _orden(rng, rng.choice(["pendiente", "pagado", "preparando"]), paid=True)
        elif caso == "no_cancelable":
            o = _orden(rng, rng.choice(["enviado", "entregado"]), delivered_days=rng.randint(1, 10))
        elif caso == "ya_cancelado":
            o = _orden(rng, "cancelado", cancel_fee=Decimal("0.00"))
        else:
            o = _orden(rng, "pagado")
        email = _cliente(rng)[1] if caso == "no_encontrado" else o.email
        if caso == "ejecutado":
            repo = _repo(o)
            prev = tools.preview_cancel(repo, o.code, email)
            tr = tools.do_cancel(repo, o.code, email, "cliente")
            esc.append(_esc("cancel_order", caso, "ejecutar", tr, o, email, confirm=rng.choice(AFIRMATIVOS), prev=prev))
        else:
            tr = tools.preview_cancel(_repo(o), o.code, email)
            esc.append(_esc("cancel_order", caso, "preview", tr, o, email, awaiting=caso == "cancelable"))

    # Cargo por cancelación
    for caso in _repartir(rng, 60, [("encontrado", 50), ("no_encontrado", 10)]):
        o = _orden(rng, rng.choice(["pendiente", "pagado", "preparando", "preparando", "enviado", "entregado"]),
                   delivered_days=rng.randint(1, 10))
        email = o.email if caso == "encontrado" else _cliente(rng)[1]
        esc.append(_esc("check_cancellation_fee", caso, "consulta",
                        tools.lookup_order(_repo(o), o.code, email), o, email))

    # Reembolso
    for caso in _repartir(rng, 60, [("elegible", 16), ("fuera_de_plazo", 10), ("no_entregado", 8),
                                    ("ya_solicitado", 6), ("no_encontrado", 4), ("ejecutado", 16)]):
        refunds = []
        if caso in ("elegible", "ejecutado"):
            if rng.random() < 0.7:
                o = _orden(rng, "entregado", delivered_days=rng.randint(0, 7))
            else:
                o = _orden(rng, "cancelado", paid=True, cancel_fee=rng.choice([Decimal("0.00"), Decimal("5.00")]))
        elif caso == "fuera_de_plazo":
            o = _orden(rng, "entregado", delivered_days=rng.randint(8, 30))
        elif caso == "no_entregado":
            o = _orden(rng, rng.choice(["pagado", "preparando", "enviado"]))
        elif caso == "ya_solicitado":
            o = _orden(rng, "entregado", delivered_days=rng.randint(1, 6))
            refunds = [_refund(rng, o, rng.choice(["solicitado", "aprobado"]))]
        else:
            o = _orden(rng, "entregado", delivered_days=2)
        email = _cliente(rng)[1] if caso == "no_encontrado" else o.email
        repo = _repo(o, refunds)
        if caso == "ejecutado":
            prev = tools.preview_refund(repo, o.code, email, NOW)
            tr = tools.do_refund(repo, o.code, email, "cliente", NOW)
            esc.append(_esc("get_refund", caso, "ejecutar", tr, o, email, confirm=rng.choice(AFIRMATIVOS), prev=prev))
        else:
            tr = tools.preview_refund(repo, o.code, email, NOW)
            esc.append(_esc("get_refund", caso, "preview", tr, o, email, awaiting=caso == "elegible"))

    # Seguimiento de reembolso
    for caso in _repartir(rng, 60, [("encontrado", 50), ("no_encontrado", 10)]):
        o = _orden(rng, "entregado", delivered_days=rng.randint(2, 9))
        r = _refund(rng, o, rng.choice(["solicitado", "aprobado", "rechazado", "reembolsado"]))
        email = o.email if caso == "encontrado" else _cliente(rng)[1]
        tr = tools.lookup_refund(_repo(o, [r]), r.code, email)
        esc.append(_esc("track_refund", caso, "consulta", tr, None, email, refund_code=r.code))

    # Política de devoluciones (sin herramienta)
    for _ in range(60):
        esc.append(_esc("check_refund_policy", "politica", "consulta", None))

    # Búsqueda de productos
    for caso in _repartir(rng, 40, [("con_resultados", 32), ("sin_resultados", 8)]):
        while True:
            q = rng.choice(BUSQUEDAS if caso == "con_resultados" else SIN_RESULTADOS)
            tr = tools.find_products(MemoryRepo(_PRODUCTS, [], []), q)
            if bool(tr.data["products"]) == (caso == "con_resultados"):
                break
        e = _esc("product_search", caso, "consulta", tr)
        e["consulta"] = q
        esc.append(e)
    return esc


def contexto(e: dict) -> str:
    pols = policies_for_intent(e["intent"])
    if e["intent"] == "product_search":
        pols = [d for d in POLICY_DOCS if d["slug"] == "envios"]
    return build_context_block(e["tool_result"], pols, [], awaiting_confirmation=e["awaiting_confirmation"])


INSTRUCCION = """Generas datos de entrenamiento para "Fácil", la asistente de CompraFácil Trujillo (Perú).
Te doy un ESCENARIO y el CONTEXTO exacto que verá Fácil (prompt de sistema con "Datos del sistema" y políticas).

Escribe en español peruano natural:
- "user": el mensaje del cliente. Debe ser coherente con el escenario; si el escenario trae código de pedido,
  código de reembolso o correo, el cliente los menciona tal cual. Varía el tono (formal, informal, apurado, molesto,
  con faltas de ortografía leves). No menciones nada que contradiga los datos.
{extra}
- "response": la respuesta ideal de Fácil: tutea, cordial, máximo 100 palabras, usa SOLO los datos del CONTEXTO
  (estado, fechas, montos, códigos exactamente como aparecen; montos con el formato S/ 123.45). Si "found" es false,
  explica que no se encontró un pedido con esos datos y pide verificar el código y el correo, sin revelar nada más.
  Si hay acción pendiente de confirmación, resume la acción y el cargo o monto y pide responder "sí".
  Pide responder "sí" SOLO si el CONTEXTO tiene "Acción pendiente de confirmación"; si no la tiene y el cliente
  podría querer cancelar o pedir un reembolso, dile que puede solicitártelo.
  Si la acción se ejecutó, confirma con los datos exactos y el siguiente paso. Si no es posible, explica el motivo
  según las políticas y ofrece la alternativa. No inventes enlaces, plazos ni canales que no estén en el contexto.

Responde ÚNICAMENTE con JSON: {claves}"""

EXTRA_EJECUTAR = ('- "confirmacion": el mensaje ANTERIOR de Fácil, escrito con los DATOS PREVIOS (antes de ejecutar): '
                  'resume la acción que se HARÁ (cancelación con su cargo, o reembolso con su monto) y pide al cliente '
                  'confirmar respondiendo "sí". Usa tiempo futuro: todavía NO se hizo nada.')


def _prompt(e: dict, ctx: str) -> list[dict]:
    ejecutar = e["tipo"] == "ejecutar"
    claves = '{"user": "...", "confirmacion": "...", "response": "..."}' if ejecutar else '{"user": "...", "response": "..."}'
    esc = {k: e[k] for k in ("intent", "caso", "codigo", "email", "refund_code") if e.get(k)}
    if e.get("consulta"):
        esc["busqueda_del_cliente"] = e["consulta"]
    if ejecutar:
        esc["nota"] = (f"El cliente ya pidió la acción y Fácil pidió confirmación; el último mensaje del cliente es "
                       f"'{e['confirmacion_usuario']}'. 'user' es el primer mensaje del cliente (la solicitud).")
    previos = ""
    if ejecutar:
        previos = "\n\nDATOS PREVIOS (para 'confirmacion'):\n" + json.dumps(e["preview_result"], ensure_ascii=False, indent=2)
    return [{"role": "system", "content": INSTRUCCION.format(extra=EXTRA_EJECUTAR if ejecutar else "", claves=claves)},
            {"role": "user", "content": json.dumps({"ESCENARIO": esc}, ensure_ascii=False, indent=2)
             + previos + "\n\nCONTEXTO (para 'response'):\n" + ctx}]


def a_fila(e: dict, ctx: str, out: dict) -> dict:
    if e["tipo"] == "ejecutar":
        history = [{"role": "user", "content": out["user"]}, {"role": "assistant", "content": out["confirmacion"]}]
        user = e["confirmacion_usuario"]
    else:
        history, user = [], out["user"]
    msgs = build_messages(ctx, history, user) + [{"role": "assistant", "content": out["response"]}]
    return {"messages": msgs, "intent": e["intent"], "source": "sintetico", "caso": e["caso"]}


_PASADO = re.compile(r"\b(he (solicitado|registrado|cancelado|procesado|iniciado)|ya (fue|está|ha sido)|"
                     r"ha sido (cancelado|registrad|procesad))", re.I)


def _valido(e: dict, out: dict | None) -> list[str]:
    if not out:
        return ["json"]
    probs = validar_ejemplo({"instruction": out["user"], "response": out["response"],
                             **({"tool_data": e["tool_result"]} if e["tool_result"] else {})})
    if "confirmacion" in out:
        probs += [p for p in validar_ejemplo({"instruction": out["user"], "response": out["confirmacion"],
                                              "tool_data": e["preview_result"]}) if p != "idioma"]
        if _PASADO.search(out["confirmacion"]):
            probs.append("confirmacion_prematura")
    for k in ("codigo", "refund_code", "email"):
        if e.get(k) and e[k].lower() not in out["user"].lower():
            probs.append(f"falta_{k}")
    return probs


from common import DATA_DIR, RESULTS_DIR, validar_ejemplo, write_jsonl  # noqa: E402


@app.local_entrypoint()
def main(limite: int = 0):
    esc = generar_escenarios(42)
    if limite:
        esc = random.Random(7).sample(esc, limite)
    ctxs = [contexto(e) for e in esc]
    gen = Generador()
    filas, descartes, pendientes = [], [], list(range(len(esc)))
    for intento, temp in ((1, 0.7), (2, 0.5)):
        claves = [("user", "confirmacion", "response") if esc[i]["tipo"] == "ejecutar" else ("user", "response")
                  for i in pendientes]
        textos = gen.generar.remote([_prompt(esc[i], ctxs[i]) for i in pendientes], temperature=temp, seed=intento)
        siguientes = []
        for i, k, t in zip(pendientes, claves, textos):
            out = parsear_json(t, k)
            probs = _valido(esc[i], out)
            if not probs:
                filas.append(a_fila(esc[i], ctxs[i], out))
            elif intento == 1:
                siguientes.append(i)
            else:
                descartes.append({"intent": esc[i]["intent"], "caso": esc[i]["caso"], "problemas": probs,
                                  "salida": t[:600]})
        pendientes = siguientes
    write_jsonl(DATA_DIR / ("sinteticos_prueba.jsonl" if limite else "sinteticos.jsonl"), filas)
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "descartes_sinteticos.json").write_text(json.dumps(descartes, ensure_ascii=False, indent=2),
                                                           encoding="utf-8")
    print(f"válidos: {len(filas)}  descartados: {len(descartes)} ({100 * len(descartes) / max(1, len(esc)):.1f} %)")
