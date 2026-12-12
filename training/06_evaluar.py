"""Evaluación comparativa: modelo base, base + ejemplos Bitext (enfoque original) y modelo ajustado con QLoRA.

Uso: PYTHONUTF8=1 modal run training/06_evaluar.py [--limite 40]
Salida: training/results/eval_resumen.{md,json}, training/results/eval_respuestas.jsonl y
        la sección "evaluacion" de web/content/proyecto.json
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "training"), str(ROOT / "api")]

BASE = "Qwen/Qwen3-4B-Instruct-2507"
AJUSTADO = "FabrizzioSV/qwen3-4b-comprafacil-es"
JUEZ = "Qwen/Qwen3-30B-A3B-Instruct-2507-FP8"
GEN = {"temperature": 0.3, "top_p": 0.9, "max_tokens": 320, "seed": 42}
CONFIGS = ("base", "base_fewshot", "ajustado")

_EJEMPLOS = re.compile(r"\n\n### Ejemplos de referencia \(estilo, no datos\)\n.*\Z", re.S)


# ------------------------------------------------------------------ utilidades (probadas en local)
def sin_ejemplos(sistema: str) -> str:
    return _EJEMPLOS.sub("", sistema)


def con_ejemplos(sistema: str, ejemplos: list[dict]) -> str:
    from app.prompt import build_context_block
    return sin_ejemplos(sistema) + "\n\n" + build_context_block(None, [], ejemplos) if ejemplos else sistema


def _percentil(xs: list[float], p: float) -> float:
    xs = sorted(xs)
    k = (len(xs) - 1) * p
    f = int(k)
    return xs[f] + (xs[min(f + 1, len(xs) - 1)] - xs[f]) * (k - f)


def agregar(filas: list[dict], claves: list[str]) -> dict:
    out = {k: round(statistics.mean(f[k] for f in filas), 2) for k in claves}
    if "lat" in claves:
        lats = [f["lat"] for f in filas]
        out["lat_p50"] = round(_percentil(lats, 0.5), 2)
        out["lat_p95"] = round(_percentil(lats, 0.95), 2)
    return out


_ESTADO_PALABRAS = {
    "pendiente": ["pendiente"], "pagado": ["pagado", "pago"], "preparando": ["prepar"],
    "enviado": ["enviado", "en camino", "tránsito", "transito"], "entregado": ["entregado", "entrega"],
    "cancelado": ["cancelado", "cancel"],
    "solicitado": ["solicitad"], "aprobado": ["aprobad"], "rechazado": ["rechazad"], "reembolsado": ["reembolsado", "abonado"],
}


def usa_datos_correctos(respuesta: str, tool: dict | None) -> bool:
    """El código aparece y el estado mencionado coincide con el de los datos del sistema."""
    if not tool:
        return True
    d = tool.get("data", {})
    if d.get("found") is False:
        return not re.search(r"\bCF-\d{4,6}\b.*\b(enviado|entregado|pagado)\b", respuesta, re.I)
    obj = d.get("order") or d.get("refund") or {}
    code, status = obj.get("code"), obj.get("status")
    if code and code not in respuesta:
        return False
    if status:
        r = respuesta.lower()
        otros = [s for s in _ESTADO_PALABRAS if s != status and s not in ("pagado",)]
        if any(w in r for w in _ESTADO_PALABRAS.get(status, [status])):
            return True
        return not any(w in r for s in otros for w in _ESTADO_PALABRAS[s])
    return True


# ------------------------------------------------------------------ Modal
app = modal.App("comprafacil-evaluacion")
imagen = (
    modal.Image.from_registry("nvidia/cuda:12.9.0-devel-ubuntu22.04", add_python="3.12")
    .entrypoint([])
    .uv_pip_install("vllm==0.13.0", "huggingface-hub==0.36.0", "rouge-score==0.1.2", "bert-score==0.3.13")
    .env({"HF_XET_HIGH_PERFORMANCE": "1"})
    .add_local_file(str(Path(__file__).resolve().parents[1] / "serving" / "plantilla_chat.jinja"), "/root/plantilla_chat.jinja")
)
vols = {"/root/.cache/huggingface": modal.Volume.from_name("hf-cache", create_if_missing=True),
        "/root/.cache/vllm": modal.Volume.from_name("vllm-cache", create_if_missing=True)}


@app.function(image=imagen, gpu="L40S", timeout=3600, volumes=vols)
def generar(modelo: str, conversaciones: list[list[dict]], n_latencia: int = 20) -> dict:
    import time

    import vllm

    ajustado = modelo.startswith("FabrizzioSV/")
    # Tokenizador del base: el guardado en Colab usa el formato de transformers 5 (vocabulario idéntico).
    llm = vllm.LLM(model=modelo, tokenizer="Qwen/Qwen3-4B-Instruct-2507" if ajustado else None,
                   max_model_len=4096, gpu_memory_utilization=0.85)
    params = vllm.SamplingParams(**GEN)
    # El modelo ajustado usa la misma plantilla que en producción (bloque <think></think> vacío ya abierto).
    plantilla = open("/root/plantilla_chat.jinja").read() if ajustado else None
    salidas = llm.chat(conversaciones, sampling_params=params, use_tqdm=False, chat_template=plantilla)
    textos = [re.sub(r"^(?:\s*</?(?:think|tool_call)>)+\s*", "", o.outputs[0].text).strip() for o in salidas]
    lat = []
    for c in conversaciones[:n_latencia]:  # latencia de una solicitud aislada (como en producción)
        t0 = time.time()
        llm.chat([c], sampling_params=params, use_tqdm=False, chat_template=plantilla)
        lat.append(time.time() - t0)
    return {"textos": textos, "latencias": lat}


@app.function(image=imagen, gpu="L40S", timeout=3600, volumes=vols)
def puntuar(referencias: list[str], candidatos: dict[str, list[str]], prompts_juez: dict[str, list[list[dict]]]) -> dict:
    import vllm
    from bert_score import score as bertscore
    from rouge_score import rouge_scorer

    sc = rouge_scorer.RougeScorer(["rougeL"])
    out = {}
    for cfg, cands in candidatos.items():
        _, _, f1 = bertscore(cands, referencias, lang="es", verbose=False, batch_size=32)
        out[cfg] = {"rougeL": [sc.score(r, c)["rougeL"].fmeasure for r, c in zip(referencias, cands)],
                    "bertscore": f1.tolist()}
    import gc

    import torch
    gc.collect()
    torch.cuda.empty_cache()
    juez = vllm.LLM(model=JUEZ, max_model_len=6144, gpu_memory_utilization=0.85)
    p = vllm.SamplingParams(temperature=0, max_tokens=120)
    for cfg, convs in prompts_juez.items():
        out[cfg]["juez"] = [o.outputs[0].text for o in juez.chat(convs, sampling_params=p, use_tqdm=False)]
    return out


RUBRICA = """Eres un evaluador estricto de respuestas de atención al cliente de una tienda peruana.
Recibirás el CONTEXTO que tenía el asistente (datos del sistema y políticas), el mensaje del cliente y la RESPUESTA.
Califica de 1 a 5:
- comprension: entiende lo que pide el cliente.
- siguiente_paso: da un siguiente paso claro y útil.
- fidelidad: 5 si todo dato (estado, montos, fechas, plazos, enlaces, canales) está respaldado por el CONTEXTO;
  1 si inventa datos o contradice el contexto.
- tono: español claro, cordial y breve.
Responde SOLO con JSON: {"comprension": n, "siguiente_paso": n, "fidelidad": n, "tono": n}"""


def _juez_prompt(sistema: str, cliente: str, respuesta: str) -> list[dict]:
    ctx = sistema.split("\n\n", 1)[1] if "\n\n###" in sistema else "(sin contexto)"
    return [{"role": "system", "content": RUBRICA},
            {"role": "user", "content": f"CONTEXTO:\n{sin_ejemplos(ctx)[:5000]}\n\nCLIENTE: {cliente}\n\nRESPUESTA: {respuesta}"}]


def _notas(texto: str) -> dict | None:
    m = re.search(r"\{.*\}", texto, re.S)
    try:
        d = json.loads(m.group(0)) if m else None
        return {k: float(d[k]) for k in ("comprension", "siguiente_paso", "fidelidad", "tono")}
    except (TypeError, KeyError, ValueError, json.JSONDecodeError):
        return None


def _tool_de(sistema: str) -> dict | None:
    m = re.search(r"### Datos del sistema\n(\{.*?\n\})", sistema, re.S)
    return json.loads(m.group(1)) if m else None


@app.local_entrypoint()
def main(limite: int = 0, ajustado: str = AJUSTADO, publicar: bool = True):
    import random

    from common import DATA_DIR, RESULTS_DIR, proporcion_es, read_jsonl, write_jsonl

    test = read_jsonl(DATA_DIR / "test.jsonl")
    if limite:
        test = random.Random(42).sample(test, limite)
    kb = read_jsonl(DATA_DIR / "kb_examples.jsonl")
    por_intent: dict[str, list[dict]] = {}
    for e in kb:
        por_intent.setdefault(e["intent"], []).append(e)

    prompts: dict[str, list[list[dict]]] = {c: [] for c in CONFIGS}
    for f in test:
        msgs = f["messages"][:-1]
        base = [{**msgs[0], "content": sin_ejemplos(msgs[0]["content"])}] + msgs[1:]
        few = [{**msgs[0], "content": con_ejemplos(msgs[0]["content"], por_intent.get(f["intent"], [])[:2])}] + msgs[1:]
        prompts["base"].append(base)
        prompts["base_fewshot"].append(few)
        prompts["ajustado"].append(base)

    print(f"generando {len(test)} respuestas × 3 configuraciones…")
    h_base = generar.spawn(BASE, prompts["base"])
    h_few = generar.spawn(BASE, prompts["base_fewshot"])
    h_aj = generar.spawn(ajustado, prompts["ajustado"])
    gen = {"base": h_base.get(), "base_fewshot": h_few.get(), "ajustado": h_aj.get()}

    refs = [f["messages"][-1]["content"] for f in test]
    clientes = [f["messages"][-2]["content"] for f in test]
    sistemas = [f["messages"][0]["content"] for f in test]
    juez = {c: [_juez_prompt(s, u, r) for s, u, r in zip(sistemas, clientes, gen[c]["textos"])] for c in CONFIGS}
    print("puntuando (ROUGE-L, BERTScore, juez)…")
    pts = puntuar.remote(refs, {c: gen[c]["textos"] for c in CONFIGS}, juez)

    resumen, detalle = {}, []
    for c in CONFIGS:
        filas = []
        for i, f in enumerate(test):
            texto = gen[c]["textos"][i]
            notas = _notas(pts[c]["juez"][i]) or {}
            fila = {"rougeL": pts[c]["rougeL"][i], "bertscore": pts[c]["bertscore"][i],
                    "espanol": float(proporcion_es(texto) >= 0.15), "palabras": len(texto.split()),
                    "datos_ok": float(usa_datos_correctos(texto, _tool_de(sistemas[i]))), **notas}
            filas.append(fila)
            detalle.append({"config": c, "id": f["id"], "intent": f["intent"], "source": f["source"],
                            "cliente": clientes[i], "referencia": refs[i], "respuesta": texto, **fila})
        claves = ["rougeL", "bertscore", "espanol", "palabras", "datos_ok"]
        validas = [f for f in filas if "fidelidad" in f]
        r = agregar(filas, claves)
        if validas:
            r |= agregar(validas, ["comprension", "siguiente_paso", "fidelidad", "tono"])
        r |= agregar([{"lat": x} for x in gen[c]["latencias"]], ["lat"])
        resumen[c] = r
        print(c, r)

    RESULTS_DIR.mkdir(exist_ok=True)
    write_jsonl(RESULTS_DIR / "eval_respuestas.jsonl", detalle)
    (RESULTS_DIR / "eval_resumen.json").write_text(json.dumps({"n": len(test), "resumen": resumen}, ensure_ascii=False,
                                                              indent=2), encoding="utf-8")
    nombres = {"base": "Qwen3-4B base", "base_fewshot": "Base + 2 ejemplos Bitext", "ajustado": "Ajustado QLoRA"}
    cols = ["Configuración", "ROUGE-L", "BERTScore", "Fidelidad (1-5)", "Siguiente paso (1-5)", "Datos correctos",
            "Latencia p50 (s)"]
    filas_tabla = [[nombres[c], resumen[c]["rougeL"], resumen[c]["bertscore"], resumen[c].get("fidelidad", "—"),
                    resumen[c].get("siguiente_paso", "—"), f"{resumen[c]['datos_ok'] * 100:.0f} %", resumen[c]["lat_p50"]]
                   for c in CONFIGS]
    md = [f"# Evaluación ({len(test)} consultas del split de prueba)", "", "| " + " | ".join(cols) + " |",
          "|" + "---|" * len(cols)] + ["| " + " | ".join(map(str, f)) + " |" for f in filas_tabla]
    md += ["", "## Ejemplos lado a lado", ""]
    for i in random.Random(1).sample(range(len(test)), min(6, len(test))):
        md += [f"**Cliente ({test[i]['intent']}):** {clientes[i]}", ""]
        for c in CONFIGS:
            md += [f"- *{nombres[c]}:* {gen[c]['textos'][i]}"]
        md += [f"- *Referencia:* {refs[i]}", ""]
    (RESULTS_DIR / "eval_resumen.md").write_text("\n".join(md), encoding="utf-8")

    if not publicar:
        print("prueba: no se actualiza web/content/proyecto.json")
        return
    p = ROOT / "web/content/proyecto.json"
    datos = json.loads(p.read_text(encoding="utf-8"))
    datos["evaluacion"] = {"columnas": cols, "filas": filas_tabla}
    p.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("listo: training/results/eval_resumen.md")
