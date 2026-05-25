import time

from fastapi import APIRouter, HTTPException

from app.config import get_settings
from app.models import (
    ChatMessage,
    HealthResponse,
    MessageDirection,
    SimulateRequest,
    SimulateResponse,
)
from app.restaurant.service import restaurant_service
from app.routes.webhook import process_simulated_webhook
from app.store import message_store

router = APIRouter(prefix="/api", tags=["api"])

MODE_LABELS = {
    "full": "Tam entegrasyon",
    "local_whatsapp_mock": "WhatsApp simülasyonu",
    "rules_engine": "Kural tabanlı yanıt",
    "simulation": "Yerel simülasyon",
}


def _resolve_mode() -> tuple[str, str]:
    settings = get_settings()
    if settings.llm_configured and settings.whatsapp_configured:
        mode = "full"
    elif settings.llm_configured:
        mode = "local_whatsapp_mock"
    elif settings.whatsapp_configured:
        mode = "rules_engine"
    else:
        mode = "simulation"
    return mode, MODE_LABELS[mode]


def _require_debug() -> None:
    if not get_settings().debug:
        raise HTTPException(status_code=404, detail="Not found")


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    settings = get_settings()
    mode, mode_label = _resolve_mode()

    return HealthResponse(
        status="ok",
        whatsapp_configured=settings.whatsapp_configured,
        llm_configured=settings.llm_configured,
        mode=mode,
        mode_label=mode_label,
    )


@router.post("/simulate", response_model=SimulateResponse)
async def simulate_message(body: SimulateRequest) -> SimulateResponse:
    _require_debug()

    started = time.perf_counter()
    outgoing = await process_simulated_webhook(body.phone, body.text)
    elapsed_ms = int((time.perf_counter() - started) * 1000)

    incoming = ChatMessage(
        phone=body.phone,
        text=body.text,
        direction=MessageDirection.INCOMING,
        source="simulator",
    )

    return SimulateResponse(
        incoming=incoming,
        outgoing=outgoing,
        processing_ms=elapsed_ms,
    )


@router.get("/messages/{phone}", response_model=list[ChatMessage])
async def get_messages(phone: str, limit: int = 50) -> list[ChatMessage]:
    _require_debug()
    return message_store.get_conversation(phone, limit=limit)


@router.get("/phones", response_model=list[str])
async def list_phones() -> list[str]:
    _require_debug()
    return message_store.list_phones()


@router.get("/restaurant/tables")
async def restaurant_tables() -> list[dict]:
    _require_debug()
    return [
        {
            "number": table.number,
            "capacity": table.capacity,
            "location": table.location,
        }
        for table in restaurant_service.list_tables()
    ]


@router.get("/restaurant/reservations")
async def restaurant_reservations() -> list[dict]:
    _require_debug()
    return [
        {
            "id": reservation.id,
            "table_number": reservation.table_number,
            "guest_name": reservation.guest_name,
            "guest_count": reservation.guest_count,
            "phone": reservation.phone,
            "date": reservation.reservation_date.isoformat(),
            "time": reservation.reservation_time.strftime("%H:%M"),
        }
        for reservation in restaurant_service.list_all_reservations()
    ]
