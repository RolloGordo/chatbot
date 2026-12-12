"""Traduce y adapta la muestra de Bitext al español de CompraFácil Trujillo usando vLLM en Modal.

Uso (desde la raíz del repo):
    PYTHONUTF8=1 modal run training/02_traducir_modal.py            # todo
    PYTHONUTF8=1 modal run training/02_traducir_modal.py --limite 20  # prueba rápida

Entrada:  training/data/bitext_sample.jsonl  (Task 1)
Salida:   training/data/bitext_es.jsonl, training/results/descartes_traduccion.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "training"))
sys.path.insert(0, str(ROOT / "api"))

MODELO = "Qwen/Qwen3-30B-A3B-Instruct-2507-FP8"
GPU = "L40S"
MINUTOS = 60

app = modal.App("comprafacil-traduccion")

vllm_image = (
    modal.Image.from_registry("nvidia/cuda:12.9.0-devel-ubuntu22.04", add_python="3.12")
    .entrypoint([])
    .uv_pip_install("vllm==0.13.0", "huggingface-hub==0.36.0")
    .env({"HF_XET_HIGH_PERFORMANCE": "1"})
)
hf_cache = modal.Volume.from_name("hf-cache", create_if_missing=True)
vllm_cache = modal.Volume.from_name("vllm-cache", create_if_missing=True)

INSTRUCCION_TRADUCTOR = """Eres un redactor experto en atención al cliente en español peruano.
Recibirás un ejemplo en inglés del dataset Bitext (consulta del cliente y respuesta del agente) y el CONTEXTO
que tendrá la asistente "Fácil" de la tienda CompraFácil Trujillo al responder.

Tu tarea es producir una versión en español para entrenar a Fácil:
1. "instruction": traduce la consulta del cliente al español peruano natural. Conserva el registro (informal,
   con errores de tipeo o formal) y la intención. Si la consulta tiene placeholders como {{Order Number}},
   reemplázalos por un valor concreto realista (por ejemplo, un código CF-1234 con 4 dígitos al azar) o elimínalos.
2. "response": reescribe la respuesta del agente en español, tuteando, cordial y breve (máximo 110 palabras),
   coherente con el CONTEXTO:
   - Usa SOLO los datos de la tienda y las políticas del CONTEXTO. No inventes plazos, montos, enlaces,
     secciones de la web ni canales que no aparezcan ahí.
   - Si el CONTEXTO indica "Datos que faltan", la respuesta debe pedirlos amablemente en lugar de
     inventar el estado del pedido.
   - Si la consulta pide algo que la tienda no gestiona por chat, ofrece atención humana con los datos de contacto del CONTEXTO.
   - No dejes placeholders con llaves {{ }}.
   - Termina con un siguiente paso claro.
Datos de la tienda: web comprafacil.pe (sección "Mis pedidos"), teléfono (044) 555-0123,
correo soporte@comprafacil.pe, atención de lunes a sábado de 9:00 a 19:00.

Responde ÚNICAMENTE con un objeto JSON: {"instruction": "...", "response": "..."}"""


def _mensaje(row: dict) -> list[dict]:
    contenido = json.dumps({
        "consulta_original": row["instruction"],
        "respuesta_original": row["response"],
        "intencion": row["intent"],
        "CONTEXTO": row["context_block"] or "(sin contexto adicional)",
    }, ensure_ascii=False, indent=2)
    return [{"role": "system", "content": INSTRUCCION_TRADUCTOR},
            {"role": "user", "content": contenido}]


_JSON = re.compile(r"\{.*\}", re.S)


def parsear(texto: str) -> dict | None:
    m = _JSON.search(texto)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    if isinstance(obj, dict) and isinstance(obj.get("instruction"), str) and isinstance(obj.get("response"), str):
        return {"instruction": obj["instruction"].strip(), "response": obj["response"].strip()}
    return None


@app.cls(image=vllm_image, gpu=GPU, timeout=MINUTOS * 60,
         volumes={"/root/.cache/huggingface": hf_cache, "/root/.cache/vllm": vllm_cache})
class Traductor:
    @modal.enter()
    def iniciar(self):
        import vllm

        self.llm = vllm.LLM(model=MODELO, max_model_len=4096, gpu_memory_utilization=0.92)
        self.params = vllm.SamplingParams(temperature=0.2, top_p=0.9, max_tokens=700, seed=42)

    @modal.method()
    def generar(self, conversaciones: list[list[dict]]) -> list[str]:
        salidas = self.llm.chat(conversaciones, sampling_params=self.params, use_tqdm=False)
        return [s.outputs[0].text for s in salidas]


def contexto_bitext(intent: str) -> str:
    """Contexto que tendría el modelo en producción para una consulta de esta intención sin datos."""
    from app.policies import POLICY_DOCS, policies_for_intent
    from app.prompt import build_context_block
    from common import NEED_BY_INTENT, INTENCIONES_ALCANCE

    if intent in INTENCIONES_ALCANCE:
        return build_context_block(None, policies_for_intent(intent), [], need=NEED_BY_INTENT[intent])
    contacto = [d for d in POLICY_DOCS if d["slug"] == "contacto"]
    return build_context_block(None, contacto, [])


@app.local_entrypoint()
def main(limite: int = 0, lote: int = 512):
    from common import DATA_DIR, RESULTS_DIR, read_jsonl, validar_ejemplo, write_jsonl

    filas = read_jsonl(DATA_DIR / "bitext_sample.jsonl")
    if limite:
        filas = filas[:limite]
    for f in filas:
        f["context_block"] = contexto_bitext(f["intent"])

    traductor = Traductor()
    pendientes, buenas, descartes = filas, [], []
    for intento in (1, 2):
        siguientes = []
        for i in range(0, len(pendientes), lote):
            bloque = pendientes[i:i + lote]
            textos = traductor.generar.remote([_mensaje(f) for f in bloque])
            for f, t in zip(bloque, textos):
                out = parsear(t)
                problemas = validar_ejemplo(out) if out else ["json"]
                if not problemas:
                    buenas.append({"id": f["id"], "intent": f["intent"], "instruction": out["instruction"],
                                   "response": out["response"], "context_block": f["context_block"]})
                elif intento == 1:
                    siguientes.append(f)
                else:
                    descartes.append({"id": f["id"], "problemas": problemas, "salida": t[:500]})
            print(f"intento {intento}: {min(i + lote, len(pendientes))}/{len(pendientes)}")
        pendientes = siguientes

    buenas.sort(key=lambda r: r["id"])
    write_jsonl(DATA_DIR / ("bitext_es_prueba.jsonl" if limite else "bitext_es.jsonl"), buenas)
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "descartes_traduccion.json").write_text(
        json.dumps(descartes, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"válidas: {len(buenas)}  descartadas: {len(descartes)} "
          f"({100 * len(descartes) / max(1, len(filas)):.1f} %)")
