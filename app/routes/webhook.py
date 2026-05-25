import logging

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request, Response

from app.config import get_settings
from app.models import ChatMessage, MessageDirection
from app.services.message_handler import handle_incoming_message
from app.store import message_store
from app.whatsapp.parser import build_simulated_webhook_payload, extract_incoming_messages

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhook", tags=["webhook"])


@router.get("/whatsapp")
async def verify_webhook(
    hub_mode: str = Query(alias="hub.mode", default=""),
    hub_verify_token: str = Query(alias="hub.verify_token", default=""),
    hub_challenge: str = Query(alias="hub.challenge", default=""),
) -> Response:
    settings = get_settings()
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_verify_token:
        logger.info("WhatsApp webhook verified")
        return Response(content=hub_challenge, media_type="text/plain")

    raise HTTPException(status_code=403, detail="Webhook verification failed")


@router.post("/whatsapp")
async def receive_webhook(request: Request, background_tasks: BackgroundTasks) -> dict:
    payload = await request.json()

    if payload.get("object") != "whatsapp_business_account":
        return {"status": "ignored"}

    messages = extract_incoming_messages(payload)
    for message in messages:
        background_tasks.add_task(
            handle_incoming_message,
            message.phone,
            message.text,
            source="whatsapp",
        )

    return {"status": "ok", "received": len(messages)}


async def process_simulated_webhook(phone: str, text: str) -> ChatMessage:
    payload = build_simulated_webhook_payload(phone, text)
    messages = extract_incoming_messages(payload)
    if not messages:
        raise HTTPException(status_code=400, detail="Simulated payload could not be parsed")

    return await handle_incoming_message(
        messages[0].phone,
        messages[0].text,
        source="simulator",
    )
