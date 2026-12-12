"""Estado de una conversación (serializable)."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

PendingAction = Literal["cancel", "refund", "cancel_refund"]


@dataclass
class ConversationState:
    intent: str | None = None
    order_code: str | None = None
    email: str | None = None
    refund_code: str | None = None
    pending_action: PendingAction | None = None
    turns: int = 0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "ConversationState":
        return cls(**{k: d.get(k) for k in cls.__dataclass_fields__ if k in d})
