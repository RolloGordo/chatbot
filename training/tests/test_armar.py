import importlib

armar = importlib.import_module("04_armar_dataset")


def _bitext(n_por_intent=40):
    rows = []
    for intent in ("track_order", "complaint"):
        for i in range(n_por_intent):
            rows.append({"id": f"bx-{intent}-{i}", "intent": intent, "instruction": f"consulta {intent} {i}",
                         "response": f"respuesta {intent} {i}", "context_block": "### Políticas\n**X**: y"})
    return rows


def test_split_estratificado_sin_solaparse():
    tr, va, te = armar.dividir(_bitext(), seed=42)
    ids = [set(r["id"] for r in s) for s in (tr, va, te)]
    assert not (ids[0] & ids[1]) and not (ids[0] & ids[2]) and not (ids[1] & ids[2])
    for split in (va, te):
        assert {r["intent"] for r in split} == {"track_order", "complaint"}
    assert len(tr) == 72 and len(va) == 4 and len(te) == 4


def test_ejemplos_salen_solo_de_train():
    tr, va, te = armar.dividir(_bitext(), seed=42)
    filas = armar.construir(tr, va, te, sinteticos=[], seed=42, prop_ejemplos=1.0)
    train_instr = {r["instruction"] for r in tr}
    for f in filas["val"] + filas["test"]:
        sistema = f["messages"][0]["content"]
        assert "### Ejemplos de referencia" in sistema
        usados = [line.removeprefix("Cliente: ") for line in sistema.splitlines() if line.startswith("Cliente: ")]
        assert usados and all(u in train_instr for u in usados)
        assert f["messages"][-2]["content"] not in usados


def test_formato_chat():
    tr, va, te = armar.dividir(_bitext(), seed=42)
    f = armar.construir(tr, va, te, sinteticos=[], seed=42, prop_ejemplos=0.0)["train"][0]
    assert [m["role"] for m in f["messages"]] == ["system", "user", "assistant"]
    assert f["source"] == "bitext" and f["messages"][0]["content"].startswith("Eres Fácil")
