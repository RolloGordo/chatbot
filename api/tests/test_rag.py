import asyncio

from app.rag import Retriever


class StoreFalso:
    def __init__(self):
        self.llamadas = []

    async def match_policies(self, vec, k):
        self.llamadas.append("policies")
        return [{"slug": "devoluciones", "title": "Devoluciones", "body": "b"},
                {"slug": "envios", "title": "Envíos", "body": "e"}][:k]

    async def match_examples(self, vec, intent, k):
        self.llamadas.append(("examples", intent))
        return [{"id": "bx-1", "intent": intent, "instruction": "q", "response": "r"}][:k]

    async def examples_by_intent(self, intent, k):
        self.llamadas.append(("fallback", intent))
        return [{"id": "bx-f", "intent": intent, "instruction": "qf", "response": "rf"}]


async def embed_ok(texts, kind):
    return [[0.1] * 384 for _ in texts]


async def embed_falla(texts, kind):
    raise RuntimeError("frío")


def run(r, q, intent):
    return asyncio.run(r.retrieve(q, intent))


def test_politicas_fijas_primero_y_ejemplos_por_intencion():
    store = StoreFalso()
    pols, ejs = run(Retriever(embed_ok, store), "quiero mi reembolso", "get_refund")
    # Como en el entrenamiento: solo la política de la intención, sin búsqueda semántica extra.
    assert [p["slug"] for p in pols] == ["reembolsos"] and "policies" not in store.llamadas
    assert ejs[0]["id"] == "bx-1" and ("examples", "get_refund") in store.llamadas


def test_sin_politica_fija_usa_busqueda_semantica():
    store = StoreFalso()
    pols, _ = run(Retriever(embed_ok, store), "busco ollas", "product_search")
    assert [p["slug"] for p in pols] == ["devoluciones", "envios"]


def test_respaldo_si_falla_embedding():
    store = StoreFalso()
    pols, ejs = run(Retriever(embed_falla, store), "quiero mi reembolso", "get_refund")
    assert [p["slug"] for p in pols] == ["reembolsos"]
    assert ejs[0]["id"] == "bx-f"


def test_fuera_de_alcance_incluye_contacto():
    pols, ejs = run(Retriever(embed_ok, StoreFalso()), "quiero cambiar mi dirección", "otro")
    assert "contacto" in [p["slug"] for p in pols]


def test_saludo_sin_contexto():
    store = StoreFalso()
    assert run(Retriever(embed_ok, store), "hola", "greeting") == ([], [])
    assert store.llamadas == []
