"""Descarga Bitext (revisión fija), filtra, deduplica y toma una muestra reproducible.

Uso: python training/01_preparar_bitext.py
Salida: training/data/bitext_sample.jsonl y training/data/bitext_meta.json
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
import re
import string
from collections import Counter, defaultdict
from pathlib import Path

from common import DATA_DIR, write_jsonl

REPO_ID = "bitext/Bitext-customer-support-llm-chatbot-training-dataset"
REVISION = "430d1a89bd93bd1fa23c16f29dd53e73f0087443"
FILENAME = "Bitext_Sample_Customer_Support_Training_Dataset_27K_responses-v11.csv"
SEED = 42

INTENCIONES_ALCANCE = {
    "track_order", "cancel_order", "check_cancellation_fee",
    "get_refund", "track_refund", "check_refund_policy",
}
CUOTA_ALCANCE = 170
CUOTA_RESTO = 110

_PUNCT = re.compile(f"[{re.escape(string.punctuation)}¿¡]")


def cargar_csv(path: str | Path) -> list[dict]:
    with Path(path).open(encoding="utf-8", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def filtrar(rows: list[dict]) -> list[dict]:
    """Excluye filas con lenguaje ofensivo (flag W) o campos vacíos."""
    return [
        r for r in rows
        if "W" not in (r.get("flags") or "")
        and (r.get("instruction") or "").strip()
        and (r.get("response") or "").strip()
        and (r.get("intent") or "").strip()
    ]


def _norm(text: str) -> str:
    return " ".join(_PUNCT.sub(" ", text.lower()).split())


def deduplicar(rows: list[dict]) -> list[dict]:
    vistos: set[tuple[str, str]] = set()
    out = []
    for r in rows:
        clave = (r["intent"], _norm(r["instruction"]))
        if clave not in vistos:
            vistos.add(clave)
            out.append(r)
    return out


def cuota(intent: str) -> int:
    return CUOTA_ALCANCE if intent in INTENCIONES_ALCANCE else CUOTA_RESTO


def muestrear(rows: list[dict], seed: int = SEED) -> list[dict]:
    por_intent: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        por_intent[r["intent"]].append(r)
    rng = random.Random(seed)
    out = []
    for intent in sorted(por_intent):
        grupo = por_intent[intent]
        elegidos = rng.sample(grupo, min(cuota(intent), len(grupo)))
        for n, r in enumerate(elegidos):
            out.append({
                "id": f"bx-{intent}-{n:03d}",
                "intent": intent,
                "category": r.get("category", ""),
                "instruction": r["instruction"].strip(),
                "response": r["response"].strip(),
            })
    return out


def main() -> None:
    from huggingface_hub import hf_hub_download

    path = hf_hub_download(REPO_ID, FILENAME, repo_type="dataset", revision=REVISION)
    sha = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    total = cargar_csv(path)
    limpias = deduplicar(filtrar(total))
    muestra = muestrear(limpias)
    write_jsonl(DATA_DIR / "bitext_sample.jsonl", muestra)
    meta = {
        "repo": REPO_ID, "revision": REVISION, "file": FILENAME, "sha256": sha,
        "seed": SEED, "n_total": len(total), "n_after_filter": len(limpias),
        "n_sample": len(muestra),
        "per_intent": dict(sorted(Counter(r["intent"] for r in muestra).items())),
    }
    (DATA_DIR / "bitext_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
