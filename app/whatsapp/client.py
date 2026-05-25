import httpx

from app.config import get_settings


class WhatsAppClient:
    async def send_text(self, phone: str, text: str) -> dict:
        settings = get_settings()
        if not settings.whatsapp_configured:
            return {
                "simulated": True,
                "to": phone,
                "text": text,
                "status": "sent_locally",
            }

        base_url = f"https://graph.facebook.com/{settings.whatsapp_api_version}"
        url = f"{base_url}/{settings.whatsapp_phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {settings.whatsapp_access_token}",
            "Content-Type": "application/json",
        }
        payload = {
            "messaging_product": "whatsapp",
            "to": phone,
            "type": "text",
            "text": {"body": text},
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()


whatsapp_client = WhatsAppClient()
