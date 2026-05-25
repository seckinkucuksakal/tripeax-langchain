import logging
import time

from app.agent.service import message_processor
from app.models import ChatMessage, MessageDirection
from app.store import message_store
from app.whatsapp.client import whatsapp_client

logger = logging.getLogger(__name__)


async def handle_incoming_message(
    phone: str,
    text: str,
    *,
    source: str = "simulator",
) -> ChatMessage:
    incoming = ChatMessage(
        phone=phone,
        text=text,
        direction=MessageDirection.INCOMING,
        source=source,
    )
    message_store.add(incoming)

    started = time.perf_counter()
    reply_text = await message_processor.process(phone, text)
    elapsed_ms = int((time.perf_counter() - started) * 1000)

    outgoing = ChatMessage(
        phone=phone,
        text=reply_text,
        direction=MessageDirection.OUTGOING,
        source=source,
    )
    message_store.add(outgoing)

    try:
        await whatsapp_client.send_text(phone, reply_text)
    except Exception as exc:
        logger.exception("WhatsApp send failed for %s: %s", phone, exc)

    logger.info(
        "Processed message from %s in %sms (source=%s)",
        phone,
        elapsed_ms,
        source,
    )
    return outgoing
