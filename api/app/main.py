"""API de CompraFácil: chat con streaming (SSE), feedback y endpoints de la tienda."""
from __future__ import annotations

import time
from collections import defaultdict, deque
from collections.abc import AsyncIterable, Callable
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.sse import EventSourceResponse, ServerSentEvent

from .chat import ChatService
from .config import Settings
from .domain import to_jsonable
from .llm import LLMClient, make_embed
from .rag import Retriever
from .schemas import ChatIn, FeedbackIn, OrderIn
from .tools import _order_view

LIMA = ZoneInfo("America/Lima")
RATE_LIMIT = 20  # mensajes por minuto e IP


def _producto(p) -> dict:
    return to_jsonable({"slug": p.slug, "name": p.name, "description": p.description, "category": p.category,
                        "price": p.price, "stock": p.stock, "image_url": p.image_url})


def create_app(repo=None, llm=None, embed=None, now: Callable[[], datetime] | None = None,
               web_origin: str | None = None) -> FastAPI:
    cfg = Settings.from_env()
    if repo is None and cfg.supabase_key:
        from .supabase_repo import SupabaseRepo
        repo = SupabaseRepo(cfg.supabase_url, cfg.supabase_key)
    elif repo is None:  # desarrollo local sin credenciales: datos semilla en memoria
        import logging

        from .repo import MemoryRepo
        from .seed_data import seed
        logging.getLogger(__name__).warning("SUPABASE_SERVICE_ROLE_KEY vacío: usando datos en memoria")
        repo = MemoryRepo(*seed(datetime.now(LIMA)))
    llm = llm or LLMClient(cfg.llm_base_url, cfg.llm_api_key, cfg.llm_model)
    embed = embed or make_embed(cfg.embed_url, cfg.llm_api_key)
    now = now or (lambda: datetime.now(LIMA))
    chat = ChatService(repo, llm, Retriever(embed, repo), now)

    app = FastAPI(title="CompraFácil API", version="1.0.0")
    origenes = [o for o in {web_origin or cfg.web_origin, "http://localhost:3000"} if o]
    app.add_middleware(CORSMiddleware, allow_origins=origenes, allow_methods=["GET", "POST"],
                       allow_headers=["Content-Type"])
    ventanas: dict[str, deque] = defaultdict(deque)

    def limitar(request: Request) -> None:
        ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "?").split(",")[0]
        v, ahora = ventanas[ip], time.time()
        while v and ahora - v[0] > 60:
            v.popleft()
        if len(v) >= RATE_LIMIT:
            raise HTTPException(429, "Demasiados mensajes, espera un momento.")
        v.append(ahora)

    @app.get("/health")
    async def health() -> dict:
        try:
            db = "ok" if repo.ping() else "down"
        except Exception:
            db = "down"
        return {"api": "ok", "llm": await llm.health(), "db": db}

    @app.post("/chat", response_class=EventSourceResponse, dependencies=[Depends(limitar)])
    async def chat_endpoint(body: ChatIn, request: Request) -> AsyncIterable[ServerSentEvent]:
        async for evento, datos in chat.turno(body.conversation_id, body.message,
                                              request.headers.get("user-agent", "")[:200],
                                              body.pedido_reciente.model_dump() if body.pedido_reciente else None):
            yield ServerSentEvent(data=datos, event=evento)

    @app.post("/feedback", status_code=204)
    async def feedback(body: FeedbackIn) -> Response:
        if not repo.save_feedback(body.message_id, body.rating, body.comment):
            raise HTTPException(404, "mensaje no encontrado")
        return Response(status_code=204)

    @app.get("/products")
    async def products(q: str | None = None, category: str | None = None) -> list[dict]:
        return [_producto(p) for p in repo.list_products(q, category)]

    @app.get("/products/{slug}")
    async def product(slug: str) -> dict:
        p = repo.get_product(slug)
        if not p:
            raise HTTPException(404, "producto no encontrado")
        return _producto(p)

    @app.post("/orders", status_code=201)
    async def create_order(body: OrderIn) -> dict:
        try:
            o = repo.create_order(body.customer_name.strip(), body.email, [(i.slug, i.qty) for i in body.items])
        except ValueError as e:
            raise HTTPException(409, str(e)) from e
        return {"code": o.code}

    @app.get("/orders/{code}")
    async def get_order(code: str, email: str) -> dict:
        o = repo.get_order(code.upper())
        if not o or o.email.strip().lower() != email.strip().lower():
            raise HTTPException(404, "No encontramos un pedido con ese código y correo.")
        return to_jsonable(_order_view(o))

    return app
