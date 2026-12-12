"""Embeddings multilingües (intfloat/multilingual-e5-small, 384 dimensiones) en CPU para la recuperación.

POST /embed {"texts": [...], "kind": "query" | "passage"} -> {"vectors": [[...384 floats]]}
Requiere el encabezado Authorization: Bearer <LLM_API_KEY>.
"""
from __future__ import annotations

import modal

MODELO = "intfloat/multilingual-e5-small"

image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install("sentence-transformers==3.3.1", "fastapi[standard]==0.115.6",
                    "torch==2.5.1", extra_index_url="https://download.pytorch.org/whl/cpu")
    .run_commands(f"python -c \"from sentence_transformers import SentenceTransformer; SentenceTransformer('{MODELO}')\"")
)
app = modal.App("comprafacil-embed")


@app.cls(image=image, cpu=2, memory=2048, scaledown_window=600,
         secrets=[modal.Secret.from_name("comprafacil-llm")])
class Embedder:
    @modal.enter()
    def cargar(self):
        from sentence_transformers import SentenceTransformer

        self.modelo = SentenceTransformer(MODELO, device="cpu")

    @modal.asgi_app()
    def web(self):
        import os

        from fastapi import FastAPI, Header, HTTPException
        from pydantic import BaseModel, Field

        api = FastAPI(title="comprafacil-embed")

        class Entrada(BaseModel):
            texts: list[str] = Field(min_length=1, max_length=64)
            kind: str = Field(pattern="^(query|passage)$")

        @api.get("/health")
        def health():
            return {"ok": True}

        @api.post("/embed")
        def embed(body: Entrada, authorization: str = Header(default="")):
            if authorization != f"Bearer {os.environ['LLM_API_KEY']}":
                raise HTTPException(401, "no autorizado")
            textos = [f"{body.kind}: {t}" for t in body.texts]
            vecs = self.modelo.encode(textos, normalize_embeddings=True)
            return {"vectors": [v.tolist() for v in vecs]}

        return api
