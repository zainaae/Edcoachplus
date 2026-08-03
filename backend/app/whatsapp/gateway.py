from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass(frozen=True)
class SendResult:
    ok: bool
    provider_message_id: Optional[str] = None
    error: Optional[str] = None
    raw: Optional[dict[str, Any]] = None


class WhatsAppGateway:
    """
    BSP-agnostic gateway interface.
    Implement 360dialog in sprint 1; keep the rest of the platform stable.
    """

    def send_video_template(
        self,
        *,
        to_phone: str,
        template_name: str,
        variables: list[str],
        video_url: str,
    ) -> SendResult:
        raise NotImplementedError

    def send_text_template(self, *, to_phone: str, template_name: str, variables: list[str]) -> SendResult:
        raise NotImplementedError

    def send_list_message(
        self,
        *,
        to_phone: str,
        header: str,
        body: str,
        footer: str,
        button_label: str,
        section_title: str,
        rows: list[dict[str, str]],
    ) -> SendResult:
        raise NotImplementedError


class DevNullGateway(WhatsAppGateway):
    """Local dev gateway that pretends everything was sent."""

    def send_video_template(self, *, to_phone: str, template_name: str, variables: list[str], video_url: str) -> SendResult:
        return SendResult(ok=True, provider_message_id="dev-null")

    def send_text_template(self, *, to_phone: str, template_name: str, variables: list[str]) -> SendResult:
        return SendResult(ok=True, provider_message_id="dev-null")

    def send_list_message(
        self,
        *,
        to_phone: str,
        header: str,
        body: str,
        footer: str,
        button_label: str,
        section_title: str,
        rows: list[dict[str, str]],
    ) -> SendResult:
        return SendResult(ok=True, provider_message_id="dev-null")

