"""Modelos de entrada de la API."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class PedidoRef(BaseModel):
    """Último pedido que el usuario compró o consultó en la web (lo guarda su navegador)."""
    code: str = Field(pattern=r"^CF-\d{4,6}$")
    email: str = Field(pattern=EMAIL, max_length=120)


class ChatIn(BaseModel):
    conversation_id: str | None = None
    message: str = Field(min_length=1, max_length=1000)
    pedido_reciente: PedidoRef | None = None


class FeedbackIn(BaseModel):
    message_id: str
    rating: Literal[-1, 1]
    comment: str = Field(default="", max_length=500)


class OrderItemIn(BaseModel):
    slug: str
    qty: int = Field(ge=1, le=10)


class OrderIn(BaseModel):
    customer_name: str = Field(min_length=2, max_length=80)
    email: str = Field(pattern=EMAIL, max_length=120)
    items: list[OrderItemIn] = Field(min_length=1, max_length=20)
