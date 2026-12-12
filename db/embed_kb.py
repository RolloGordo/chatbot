"""Calcula embeddings (servicio Modal) de políticas y ejemplos de referencia y los guarda en Supabase.

Uso: python db/embed_kb.py   (lee SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, EMBED_URL y LLM_API_KEY de .env)
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]


def cargar_env() -> None:
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def embed(textos: list[str]) -> list[list[float]]:
    out = []
    for i in range(0, len(textos), 32):
        r = httpx.post(f"{os.environ['EMBED_URL'].rstrip('/')}/embed", timeout=180,
                       headers={"Authorization": f"Bearer {os.environ['LLM_API_KEY']}"},
                       json={"texts": textos[i:i + 32], "kind": "passage"})
        r.raise_for_status()
        out += r.json()["vectors"]
    return out


def main() -> int:
    cargar_env()
    rest = os.environ["SUPABASE_URL"].rstrip("/") + "/rest/v1"
    key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
    h = {"apikey": key, "Authorization": f"Bearer {key}"}
    with httpx.Client(base_url=rest, headers=h, timeout=30) as c:
        pols = c.get("/policies", params={"select": "slug,title,body"}).json()
        for p, v in zip(pols, embed([f"{p['title']}. {p['body']}" for p in pols])):
            c.patch("/policies", params={"slug": f"eq.{p['slug']}"}, json={"embedding": str(v)}).raise_for_status()
        kb = [json.loads(l) for l in (ROOT / "training/data/kb_examples.jsonl").read_text(encoding="utf-8").splitlines()]
        vecs = embed([e["instruction"] for e in kb])
        filas = [{**e, "embedding": str(v)} for e, v in zip(kb, vecs)]
        c.post("/kb_examples", params={"on_conflict": "id"}, json=filas,
               headers={"Prefer": "resolution=merge-duplicates,return=minimal"}).raise_for_status()
    print(f"políticas: {len(pols)}  ejemplos: {len(filas)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
