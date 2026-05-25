from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class MessageDirection(str, Enum):
    INCOMING = "incoming"
    OUTGOING = "outgoing"


class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    phone: str
    text: str
    direction: MessageDirection
    timestamp: datetime = Field(default_factory=utc_now)
    source: str = "simulator"


class SimulateRequest(BaseModel):
    phone: str = Field(..., min_length=8, max_length=20)
    text: str = Field(..., min_length=1)


class SimulateResponse(BaseModel):
    incoming: ChatMessage
    outgoing: ChatMessage
    processing_ms: int


class HealthResponse(BaseModel):
    status: str
    whatsapp_configured: bool
    llm_configured: bool
    mode: str
    mode_label: str
