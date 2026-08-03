from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass(frozen=True)
class InboundMessage:
    phone: str
    text: Optional[str]
    interactive_row_id: Optional[str]
    raw: dict[str, Any]


def parse_inbound(payload: dict[str, Any]) -> InboundMessage:
    """
    BSP payload shapes differ (360dialog vs Twilio vs Cloud API).
    This parser is deliberately tolerant for MVP scaffolding.
    Replace with a 360dialog-specific parser in sprint 1.
    """
    phone = (
        payload.get("phone")
        or payload.get("from")
        or payload.get("contacts", [{}])[0].get("wa_id")
        or "unknown"
    )

    text = None
    interactive_row_id = None

    if isinstance(payload.get("text"), str):
        text = payload["text"]
    elif isinstance(payload.get("text"), dict):
        text = payload["text"].get("body")

    interactive = payload.get("interactive") or {}
    if isinstance(interactive, dict):
        list_reply = interactive.get("list_reply") or {}
        if isinstance(list_reply, dict):
            interactive_row_id = list_reply.get("id")

    # Some providers put list reply under "button" or "list" keys; keep raw.
    return InboundMessage(phone=str(phone), text=text, interactive_row_id=interactive_row_id, raw=payload)

