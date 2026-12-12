"""App de Modal compartida para generación por lotes con vLLM (traducción, sintéticos)."""
from __future__ import annotations

import json
import re

import modal

MODELO = "Qwen/Qwen3-30B-A3B-Instruct-2507-FP8"
GPU = "L40S"

app = modal.App("comprafacil-datos")

vllm_image = (
    modal.Image.from_registry("nvidia/cuda:12.9.0-devel-ubuntu22.04", add_python="3.12")
    .entrypoint([])
    .uv_pip_install("vllm==0.13.0", "huggingface-hub==0.36.0")
    .env({"HF_XET_HIGH_PERFORMANCE": "1"})
)
hf_cache = modal.Volume.from_name("hf-cache", create_if_missing=True)
vllm_cache = modal.Volume.from_name("vllm-cache", create_if_missing=True)


@app.cls(image=vllm_image, gpu=GPU, timeout=60 * 60,
         volumes={"/root/.cache/huggingface": hf_cache, "/root/.cache/vllm": vllm_cache})
class Generador:
    @modal.enter()
    def iniciar(self):
        import vllm

        self.llm = vllm.LLM(model=MODELO, max_model_len=6144, gpu_memory_utilization=0.92)

    @modal.method()
    def generar(self, conversaciones: list[list[dict]], temperature: float = 0.4,
                max_tokens: int = 900, seed: int = 42) -> list[str]:
        import vllm

        params = vllm.SamplingParams(temperature=temperature, top_p=0.9, max_tokens=max_tokens, seed=seed)
        salidas = self.llm.chat(conversaciones, sampling_params=params, use_tqdm=False)
        return [s.outputs[0].text for s in salidas]


_JSON = re.compile(r"\{.*\}", re.S)


def parsear_json(texto: str, claves: tuple[str, ...]) -> dict | None:
    m = _JSON.search(texto)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    if isinstance(obj, dict) and all(isinstance(obj.get(k), str) and obj[k].strip() for k in claves):
        return {k: obj[k].strip() for k in claves}
    return None
