"""Servidor OpenAI-compatible (vLLM) con el modelo de Fácil en Modal. Escala a cero cuando no hay tráfico.

Despliegue (desde la raíz del repo; PowerShell: $env:PYTHONUTF8=1):
    modal secret create comprafacil-llm LLM_API_KEY=<clave-larga-aleatoria>      # una sola vez
    MODEL_ID=FabrizzioSV/qwen3-4b-comprafacil-es modal deploy serving/llm_modal.py

Mientras el modelo ajustado no exista se puede desplegar el base (MODEL_ID por defecto) para integrar.
"""
from __future__ import annotations

import os

import modal

MODEL_ID = os.environ.get("MODEL_ID", "Qwen/Qwen3-4B-Instruct-2507")
SERVED_NAME = "comprafacil-qwen3-4b"
PORT = 8000
MINUTOS = 60

image = (
    modal.Image.from_registry("nvidia/cuda:12.9.0-devel-ubuntu22.04", add_python="3.12")
    .entrypoint([])
    .uv_pip_install("vllm==0.13.0", "huggingface-hub==0.36.0")
    .env({"HF_XET_HIGH_PERFORMANCE": "1", "MODEL_ID": MODEL_ID})
    .add_local_file("serving/plantilla_chat.jinja", "/root/plantilla_chat.jinja")
)
hf_cache = modal.Volume.from_name("hf-cache", create_if_missing=True)
vllm_cache = modal.Volume.from_name("vllm-cache", create_if_missing=True)

app = modal.App("comprafacil-llm")


@app.server(
    image=image,
    gpu="L4",
    scaledown_window=10 * MINUTOS,
    startup_timeout=15 * MINUTOS,
    volumes={"/root/.cache/huggingface": hf_cache, "/root/.cache/vllm": vllm_cache},
    secrets=[modal.Secret.from_name("comprafacil-llm")],
    port=PORT,
    target_concurrency=16,
    unauthenticated=True,  # la autenticación la hace vLLM (VLLM_API_KEY)
)
class Servidor:
    @modal.enter()
    def iniciar(self):
        import subprocess

        cmd = [
            "vllm", "serve", os.environ["MODEL_ID"],
            "--served-model-name", SERVED_NAME,
            "--host", "0.0.0.0", "--port", str(PORT),
            "--max-model-len", "4096",
            "--gpu-memory-utilization", "0.90",
            "--enforce-eager",  # arranque en frío más rápido
            "--uvicorn-log-level", "warning",
        ]
        # El modelo ajustado se entrenó con un bloque <think></think> vacío al inicio de cada respuesta.
        if os.environ["MODEL_ID"].startswith("FabrizzioSV/"):
            # El tokenizador guardado en Colab usa el formato de transformers 5, que vLLM 0.13 no lee;
            # el del modelo base es idéntico (LoRA no cambia el vocabulario).
            cmd += ["--chat-template", "/root/plantilla_chat.jinja", "--tokenizer", "Qwen/Qwen3-4B-Instruct-2507"]
        # La clave va por variable de entorno (con --api-key vLLM la imprime en los logs).
        env = {**os.environ, "VLLM_API_KEY": os.environ["LLM_API_KEY"]}
        self.proceso = subprocess.Popen(cmd, env=env)

    @modal.exit()
    def detener(self):
        self.proceso.terminate()
