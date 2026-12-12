"""Une Bitext traducido y diálogos sintéticos en splits de entrenamiento y los publica en Hugging Face.

Uso:
    python training/04_armar_dataset.py            # genera train/val/test.jsonl y kb_examples.jsonl
    python training/04_armar_dataset.py --push     # además publica FabrizzioSV/bitext-comprafacil-es
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict

from app.prompt import build_context_block, build_messages  # noqa: E402
from common import DATA_DIR, RESULTS_DIR, read_jsonl, write_jsonl  # agrega api/ al sys.path

HF_DATASET = "FabrizzioSV/bitext-comprafacil-es"
SEED = 42
PROP_EJEMPLOS = 0.3
N_KB_POR_INTENT = 4


def dividir(rows: list[dict], seed: int = SEED) -> tuple[list[dict], list[dict], list[dict]]:
    """Split 90/5/5 estratificado por intención."""
    por_intent: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        por_intent[r["intent"]].append(r)
    rng = random.Random(seed)
    tr, va, te = [], [], []
    for intent in sorted(por_intent):
        g = sorted(por_intent[intent], key=lambda r: r["id"])
        rng.shuffle(g)
        n = max(1, round(len(g) * 0.05))
        te += g[:n]
        va += g[n:2 * n]
        tr += g[2 * n:]
    return tr, va, te


def _ejemplos(pool: dict[str, list[dict]], intent: str, excluir: str, rng: random.Random) -> list[dict]:
    cand = [r for r in pool.get(intent, []) if r["instruction"] != excluir]
    return rng.sample(cand, min(2, len(cand)))


def _con_ejemplos(system: str, ejemplos: list[dict]) -> str:
    return system + "\n\n" + build_context_block(None, [], ejemplos) if ejemplos else system


def construir(tr, va, te, sinteticos: list[dict], seed: int = SEED,
              prop_ejemplos: float = PROP_EJEMPLOS) -> dict[str, list[dict]]:
    rng = random.Random(seed)
    pool: dict[str, list[dict]] = defaultdict(list)
    for r in tr:
        pool[r["intent"]].append(r)

    def fila_bitext(r: dict) -> dict:
        ej = _ejemplos(pool, r["intent"], r["instruction"], rng) if rng.random() < prop_ejemplos else []
        msgs = build_messages(r["context_block"], [], r["instruction"])
        msgs[0]["content"] = _con_ejemplos(msgs[0]["content"], ej)
        return {"messages": msgs + [{"role": "assistant", "content": r["response"]}],
                "intent": r["intent"], "source": "bitext", "id": r["id"]}

    out = {"train": [fila_bitext(r) for r in tr], "val": [fila_bitext(r) for r in va],
           "test": [fila_bitext(r) for r in te]}

    s_tr, s_va, s_te = dividir([{**s, "id": f"sx-{i:04d}"} for i, s in enumerate(sinteticos)], seed)
    for nombre, grupo in (("train", s_tr), ("val", s_va), ("test", s_te)):
        for s in grupo:
            msgs = [dict(m) for m in s["messages"]]
            if rng.random() < prop_ejemplos:
                msgs[0]["content"] = _con_ejemplos(msgs[0]["content"],
                                                   _ejemplos(pool, s["intent"], msgs[-2]["content"], rng))
            out[nombre].append({"messages": msgs, "intent": s["intent"], "source": "sintetico", "id": s["id"]})
    for nombre in out:
        rng.shuffle(out[nombre])
    return out


README = """---
license: cdla-sharing-1.0
language: [es]
task_categories: [text-generation]
tags: [customer-support, spanish, bitext, ecommerce, sft]
---
# Bitext CompraFácil (español)

Dataset de ajuste fino supervisado para **Fácil**, la asistente de atención al cliente de la tienda ficticia
*CompraFácil Trujillo* (proyecto del curso Modelos Generativos de IA, UPAO, Grupo 06).

## Origen
- **Bitext Customer Support LLM Chatbot Training Dataset** (CDLA-Sharing-1.0), revisión
  `{revision}`, SHA-256 del CSV `{sha}`. Muestra de {n_sample} ejemplos (27 intenciones, semilla 42).
- Traducido y adaptado al español peruano con `Qwen3-30B-A3B-Instruct-2507-FP8` (vLLM en Modal), usando el
  mismo contexto de sistema que verá el modelo en producción. {n_bitext} ejemplos válidos.
- {n_sint} diálogos sintéticos anclados a resultados reales de las herramientas del backend (pedidos, cancelaciones,
  reembolsos, productos), generados con el mismo modelo y validados automáticamente (idioma, longitud, placeholders,
  códigos y montos no inventados).

## Formato
Cada fila: `messages` (system/user/assistant, formato chat), `intent`, `source` (`bitext` | `sintetico`), `id`.
El 30 % de las filas incluye 2 "Ejemplos de referencia" en el prompt de sistema, tomados solo del split de train.

## Splits
{splits}

## Atribución
Datos derivados de Bitext (https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset),
distribuidos bajo la misma licencia CDLA-Sharing-1.0.
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--push", action="store_true")
    args = ap.parse_args()

    bitext = read_jsonl(DATA_DIR / "bitext_es.jsonl")
    sint = read_jsonl(DATA_DIR / "sinteticos.jsonl")
    tr, va, te = dividir(bitext)
    splits = construir(tr, va, te, sint)
    for nombre, filas in splits.items():
        write_jsonl(DATA_DIR / f"{nombre}.jsonl", filas)

    rng = random.Random(SEED)
    pool = defaultdict(list)
    for r in tr:
        pool[r["intent"]].append(r)
    kb = [{"id": r["id"], "intent": r["intent"], "instruction": r["instruction"], "response": r["response"]}
          for intent in sorted(pool) for r in rng.sample(pool[intent], min(N_KB_POR_INTENT, len(pool[intent])))]
    write_jsonl(DATA_DIR / "kb_examples.jsonl", kb)

    stats = {n: {"filas": len(f), "por_fuente": dict(Counter(x["source"] for x in f)),
                 "por_intencion": dict(sorted(Counter(x["intent"] for x in f).items()))} for n, f in splits.items()}
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "dataset_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({n: s["filas"] for n, s in stats.items()}), "kb:", len(kb))

    if args.push:
        from huggingface_hub import HfApi

        meta = json.loads((DATA_DIR / "bitext_meta.json").read_text(encoding="utf-8"))
        tabla = "\n".join(f"- `{n}`: {s['filas']} filas ({s['por_fuente']})" for n, s in stats.items())
        readme = README.format(revision=meta["revision"], sha=meta["sha256"], n_sample=meta["n_sample"],
                               n_bitext=len(bitext), n_sint=len(sint), splits=tabla)
        (DATA_DIR / "README.md").write_text(readme, encoding="utf-8")
        api = HfApi()
        api.create_repo(HF_DATASET, repo_type="dataset", exist_ok=True)
        api.upload_folder(repo_id=HF_DATASET, repo_type="dataset", folder_path=str(DATA_DIR),
                          allow_patterns=["train.jsonl", "val.jsonl", "test.jsonl", "README.md"],
                          commit_message="Dataset Bitext CompraFácil en español")
        print(f"publicado: https://huggingface.co/datasets/{HF_DATASET}")


if __name__ == "__main__":
    main()
