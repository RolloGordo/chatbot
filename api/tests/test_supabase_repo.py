"""Pruebas de integración contra el proyecto Supabase real (se omiten sin credenciales)."""
import asyncio
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

pytestmark = pytest.mark.skipif(not os.environ.get("SUPABASE_SERVICE_ROLE_KEY"), reason="sin credenciales de Supabase")


@pytest.fixture(scope="module")
def repo():
    from app.supabase_repo import SupabaseRepo
    return SupabaseRepo(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"])


def test_get_order_con_items(repo):
    o = repo.get_order("CF-1005")
    assert o.status == "preparando" and str(o.total) == "358.00" and len(o.items) == 2
    assert repo.get_order("CF-9999") is None


def test_refund_y_productos(repo):
    r = repo.get_refund("RF-2001")
    assert r.order_code == "CF-1011" and r.email == "demo6@comprafacil.pe"
    assert any("Olla" in p.name for p in repo.search_products("olla"))
    assert len(repo.list_products(category="cocina")) == 8
    assert repo.ping()


def test_herramientas_sobre_bd_real(repo):
    from app import tools
    now = datetime.now(ZoneInfo("America/Lima"))
    assert tools.lookup_order(repo, "CF-1007", "demo4@comprafacil.pe").data["order"]["status"] == "enviado"
    assert tools.preview_refund(repo, "CF-1001", "demo1@comprafacil.pe", now).data["eligible"] is True


def test_registro_y_feedback(repo):
    cid = repo.create_conversation("pytest")
    mid = repo.log_message(cid, "assistant", "hola", "greeting", None, 10)
    assert repo.save_feedback(mid, 1)
    assert not repo.save_feedback("00000000-0000-0000-0000-000000000000", 1)


def test_recuperacion_por_intencion(repo):
    ejs = asyncio.run(repo.examples_by_intent("get_refund", 2))
    assert all(e["intent"] == "get_refund" for e in ejs)
