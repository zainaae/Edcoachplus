from fastapi import APIRouter, Request

from app.core.config import settings
from app.workers.whatsapp import process_inbound_webhook

router = APIRouter()


@router.get("/webhook")
async def verify_webhook(request: Request):
    qp = request.query_params
    mode = qp.get("hub.mode")
    token = qp.get("hub.verify_token")
    challenge = qp.get("hub.challenge")

    if mode == "subscribe" and token == settings.whatsapp_webhook_verify_token and challenge:
        return int(challenge)
    return {"ok": False}


@router.post("/webhook")
async def inbound_webhook(request: Request):
    body = await request.json()
    # Important: ACK immediately; process async.
    process_inbound_webhook.delay(body)
    return {"ok": True}

