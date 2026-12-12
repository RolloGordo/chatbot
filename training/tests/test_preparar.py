import csv
import importlib

prep = importlib.import_module("01_preparar_bitext")

FIELDS = ["flags", "instruction", "category", "intent", "response"]


def _csv(tmp_path, rows):
    p = tmp_path / "b.csv"
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow(dict(zip(FIELDS, r)))
    return p


def test_excluye_ofensivos(tmp_path):
    p = _csv(tmp_path, [
        ("BW", "where is my damn order", "ORDER", "track_order", "r1"),
        ("B", "where is my order", "ORDER", "track_order", "r2"),
    ])
    rows = prep.filtrar(prep.cargar_csv(p))
    assert [r["instruction"] for r in rows] == ["where is my order"]


def test_deduplica_por_intencion(tmp_path):
    p = _csv(tmp_path, [
        ("B", "Where is my order?", "ORDER", "track_order", "r1"),
        ("B", "where is my  order", "ORDER", "track_order", "r2"),
        ("B", "where is my order", "ORDER", "cancel_order", "r3"),
    ])
    rows = prep.deduplicar(prep.cargar_csv(p))
    assert len(rows) == 2
    assert {r["intent"] for r in rows} == {"track_order", "cancel_order"}


def test_muestreo_reproducible():
    rows = [
        {"flags": "B", "instruction": f"q{i}", "category": "ORDER",
         "intent": "track_order", "response": "r"}
        for i in range(400)
    ]
    a = prep.muestrear(rows, seed=42)
    b = prep.muestrear(rows, seed=42)
    assert [r["id"] for r in a] == [r["id"] for r in b]
    assert len(a) == 170


def test_cuotas():
    assert prep.cuota("track_order") == 170
    assert prep.cuota("place_order") == 110
