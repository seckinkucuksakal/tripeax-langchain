import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.routes import api, webhook

settings = get_settings()

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

app = FastAPI(
    title=settings.app_name,
    description="WhatsApp üzerinden restoran rezervasyon asistanı",
    version="0.1.0",
)

static_dir = Path(__file__).resolve().parent.parent / "static"
static_dir.mkdir(exist_ok=True)

app.mount("/static", StaticFiles(directory=static_dir), name="static")
app.include_router(webhook.router)
app.include_router(api.router)


@app.get("/")
async def root():
    if not settings.debug:
        return {"service": settings.app_name, "status": "running"}
    return FileResponse(static_dir / "index.html")
