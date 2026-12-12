import json
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from app.llm import LLMUnavailable
from app.main import create_app
from app.repo import MemoryRepo
from app.seed_data import seed
from fastapi.testclient import TestClient

NOW = datetime(2026, 12, 12, 10, 0, tzinfo=ZoneInfo("America/Lima"))


class FakeLLM:
    def __init__(self, tokens=("Hola, ", "tu pedido ", "está en camino."), falla=False, clasif=None):
        self.tokens, self.falla, self.clasif = tokens, falla, clasif
        self.recibidos: list[list[dict]] = []

    async def stream(self, messages):
        self.recibidos.append(messages)
        if self.falla:
            raise LLMUnavailable("frío")
        for t in self.tokens:
            yield t

    async def complete(self, messages, **kw):
        if self.falla:
            raise LLMUnavailable("frío")
        return json.dumps({"intent": self.clasif or "none"})

    async def health(self):
        return "down" if self.falla else "ok"


async def embed_falla(texts, kind):
    raise RuntimeError("sin embeddings")


@pytest.fixture
def repo():
    return MemoryRepo(*seed(NOW))


def cliente(repo, llm):
    app = create_app(repo=repo, llm=llm, embed=embed_falla, now=lambda: NOW, web_origin="http://localhost:3000")
    return TestClient(app)


def eventos(resp):
    out = []
    for bloque in resp.text.strip().split("\n\n"):
        ev = dict(l.split(": ", 1) for l in bloque.splitlines() if ": " in l)
        out.append((ev.get("event"), json.loads(ev["data"])))
    return out


def test_chat_seguimiento_con_datos_reales(repo):
    llm = FakeLLM()
    r = cliente(repo, llm).post("/chat", json={"message": "¿dónde está mi pedido CF-1001? demo1@comprafacil.pe"})
    assert r.status_code == 200
    ev = eventos(r)
    assert ev[0][0] == "meta" and ev[0][1]["intent"] == "track_order" and ev[0][1]["tool"] == "lookup_order"
    assert ev[0][1]["conversation_id"]
    assert {e for e, _ in ev[1:-1]} == {"token"} and ev[-1][0] == "done"
    assert "".join(d["t"] for e, d in ev if e == "token") == "Hola, tu pedido está en camino."
    sistema = llm.recibidos[0][0]["content"]
    assert "CF-1001" in sistema and '"entregado"' in sistema
    assert len(repo.messages) == 2 and repo.messages[1]["role"] == "assistant"


def test_conversacion_mantiene_estado(repo):
    c = cliente(repo, FakeLLM())
    r1 = eventos(c.post("/chat", json={"message": "quiero cancelar mi pedido"}))
    cid = r1[0][1]["conversation_id"]
    assert r1[0][1]["need"] == ["order_code", "email"]
    r2 = eventos(c.post("/chat", json={"conversation_id": cid, "message": "CF-1003 demo2@comprafacil.pe"}))
    assert r2[0][1]["awaiting_confirmation"] is True
    r3 = eventos(c.post("/chat", json={"conversation_id": cid, "message": "sí"}))
    assert r3[0][1]["tool"] == "do_cancel" and repo.get_order("CF-1003").status == "cancelado"


def test_llm_no_disponible_emite_error(repo):
    r = cliente(repo, FakeLLM(falla=True)).post("/chat", json={"message": "hola"})
    assert r.status_code == 200
    ev = eventos(r)
    assert ev[-1] == ("error", {"code": "llm_unavailable", "retry": True})


def test_mensaje_largo_422(repo):
    assert cliente(repo, FakeLLM()).post("/chat", json={"message": "a" * 1001}).status_code == 422
    assert cliente(repo, FakeLLM()).post("/chat", json={"message": ""}).status_code == 422


def test_rate_limit(repo):
    c = cliente(repo, FakeLLM())
    codigos = [c.post("/chat", json={"message": "hola"}).status_code for _ in range(21)]
    assert codigos[:20] == [200] * 20 and codigos[20] == 429


def test_feedback(repo):
    c = cliente(repo, FakeLLM())
    done = eventos(c.post("/chat", json={"message": "hola"}))[-1][1]
    assert c.post("/feedback", json={"message_id": done["message_id"], "rating": 1}).status_code == 204
    assert c.post("/feedback", json={"message_id": done["message_id"], "rating": 0}).status_code == 422
    assert repo.feedback[done["message_id"]]["rating"] == 1


def test_health(repo):
    assert cliente(repo, FakeLLM()).get("/health").json() == {"api": "ok", "llm": "ok", "db": "ok"}
    assert cliente(repo, FakeLLM(falla=True)).get("/health").json()["llm"] == "down"


def test_productos_y_checkout(repo):
    c = cliente(repo, FakeLLM())
    prods = c.get("/products", params={"category": "cocina"}).json()
    assert len(prods) == 8 and all(p["category"] == "cocina" for p in prods)
    assert c.get("/products/olla-antiadherente-24").json()["price"] == "89.90"
    assert c.get("/products/no-existe").status_code == 404
    r = c.post("/orders", json={"customer_name": "Eva Paz", "email": "eva@x.pe",
                                "items": [{"slug": "sarten-28", "qty": 2}]})
    code = r.json()["code"]
    pedido = c.get(f"/orders/{code}", params={"email": "EVA@x.pe"}).json()
    assert pedido["status"] == "pagado" and pedido["total"] == "139.80"
    assert c.get(f"/orders/{code}", params={"email": "otro@x.pe"}).status_code == 404


def test_cors_solo_origen_permitido(repo):
    c = cliente(repo, FakeLLM())
    ok = c.options("/chat", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST"})
    malo = c.options("/chat", headers={"Origin": "https://malicioso.com", "Access-Control-Request-Method": "POST"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:3000"
    assert "access-control-allow-origin" not in malo.headers


def test_chat_usa_el_pedido_reciente_de_la_web(repo):
    r = cliente(repo, FakeLLM()).post("/chat", json={
        "message": "¿dónde está mi pedido?",
        "pedido_reciente": {"code": "CF-1007", "email": "demo4@comprafacil.pe"}})
    meta = eventos(r)[0][1]
    assert meta["intent"] == "track_order" and meta["tool"] == "lookup_order" and meta["need"] == []


def test_pedido_reciente_no_pisa_el_codigo_que_escribe_el_cliente(repo):
    r = cliente(repo, FakeLLM()).post("/chat", json={
        "message": "¿dónde está mi pedido CF-1005?",
        "pedido_reciente": {"code": "CF-1007", "email": "demo4@comprafacil.pe"}})
    meta = eventos(r)[0][1]
    assert meta["intent"] == "track_order" and meta["need"] == ["email"]


def test_pedido_reciente_con_formato_invalido_422(repo):
    r = cliente(repo, FakeLLM()).post("/chat", json={"message": "hola", "pedido_reciente": {"code": "X", "email": "no"}})
    assert r.status_code == 422


def test_pedido_reciente_aplica_si_el_mensaje_nombra_el_mismo_codigo(repo):
    r = cliente(repo, FakeLLM()).post("/chat", json={
        "message": "Quiero cancelar mi pedido CF-1003",
        "pedido_reciente": {"code": "CF-1003", "email": "demo2@comprafacil.pe"}})
    meta = eventos(r)[0][1]
    assert meta["intent"] == "cancel_order" and meta["need"] == [] and meta["awaiting_confirmation"] is True


def test_el_modelo_ve_los_datos_del_pedido_reciente(repo):
    llm = FakeLLM()
    cliente(repo, llm).post("/chat", json={
        "message": "¿dónde está mi pedido?",
        "pedido_reciente": {"code": "CF-1007", "email": "demo4@comprafacil.pe"}})
    ultimo = llm.recibidos[-1][-1]
    assert ultimo["role"] == "user" and "CF-1007" in ultimo["content"] and "demo4@comprafacil.pe" in ultimo["content"]
    assert ultimo["content"].startswith("¿dónde está mi pedido?")


def test_con_datos_de_la_tienda_el_modelo_no_recibe_historial_ni_ejemplos(repo):
    llm = FakeLLM()
    c = cliente(repo, llm)
    r = c.post("/chat", json={"message": "hola"})
    cid = eventos(r)[0][1]["conversation_id"]
    c.post("/chat", json={"conversation_id": cid, "message": "¿dónde está mi pedido CF-1007? demo4@comprafacil.pe"})
    msgs = llm.recibidos[-1]
    assert [m["role"] for m in msgs] == ["system", "user"]
    assert "### Datos del sistema" in msgs[0]["content"] and "### Ejemplos" not in msgs[0]["content"]
    assert msgs[0]["content"].count("\n**") == 1  # una sola política: la de la intención


def test_sin_datos_el_historial_es_solo_el_ultimo_intercambio(repo):
    llm = FakeLLM()
    c = cliente(repo, llm)
    cid = eventos(c.post("/chat", json={"message": "hola"}))[0][1]["conversation_id"]
    c.post("/chat", json={"conversation_id": cid, "message": "quiero cancelar un pedido"})
    c.post("/chat", json={"conversation_id": cid, "message": "mmm, no sé el código"})
    msgs = llm.recibidos[-1]
    assert len(msgs) <= 4  # system + último intercambio + mensaje actual


def test_desde_el_segundo_turno_no_saluda_de_nuevo(repo):
    llm = FakeLLM(tokens=("Hola, gracias por contactarnos. ", "Tu pedido CF-1007 está en camino ", "y llega pronto."))
    c = cliente(repo, llm)
    r1 = eventos(c.post("/chat", json={"message": "hola"}))
    t1 = "".join(d["t"] for e, d in r1 if e == "token")
    assert t1.startswith("Hola")
    cid = r1[0][1]["conversation_id"]
    r2 = eventos(c.post("/chat", json={"conversation_id": cid, "message": "¿dónde está mi pedido CF-1007? demo4@comprafacil.pe"}))
    t2 = "".join(d["t"] for e, d in r2 if e == "token")
    assert t2 == "Tu pedido CF-1007 está en camino y llega pronto."


def test_propuesta_de_cancelar_y_reembolsar_llega_al_modelo_como_pregunta(repo):
    llm = FakeLLM()
    r = cliente(repo, llm).post("/chat", json={"message": "quiero que me devuelvan el dinero de CF-1003, demo2@comprafacil.pe"})
    meta = eventos(r)[0][1]
    assert meta["intent"] == "get_refund" and meta["awaiting_confirmation"] is True
    assert llm.recibidos[-1][-1]["content"].endswith("¿Pueden cancelar el pedido y devolverme el dinero?")
    assert repo.get_order("CF-1003").status == "pagado"
