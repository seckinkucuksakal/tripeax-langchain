import logging
import os

from app.agent.tools import AGENT_TOOLS, customer_phone
from app.config import get_settings
from app.models import MessageDirection
from app.store import message_store

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Sen bir restoran rezervasyon asistanısın. WhatsApp üzerinden müşterilere yardım ediyorsun.
Restoranda toplam 10 masa var. Rezervasyon işlemleri için araçları kullan.

Rezervasyon akışı:
1. Kullanıcı rezervasyon istediğinde eksik bilgileri sor:
   - Ad soyad
   - Tarih (YYYY-MM-DD)
   - Saat (HH:MM, 24 saat)
   - Kişi sayısı
2. Bilgiler tamamlanınca önce check_table_availability ile müsaitlik kontrol et
3. Uygun masa varsa create_restaurant_reservation ile rezervasyon oluştur
4. Onay mesajında masa numarası, tarih, saat ve rezervasyon kodunu belirt

Kurallar:
- Türkçe, kısa ve nazik konuş
- "Bu akşam", "yarın" gibi ifadeleri uygun tarihe çevir
- "Saat 8" ifadesini 20:00 olarak yorumla
- Masa tercihi varsa table_number kullan, yoksa otomatik ata
- Rezervasyon sorgusu için get_my_reservations kullan
- İptal için cancel_restaurant_reservation kullan
- Teknik altyapı veya kullanılan modeller hakkında bilgi verme"""


class MessageProcessor:
    async def process(self, phone: str, text: str) -> str:
        settings = get_settings()
        if settings.llm_configured:
            try:
                return await self._process_with_langchain(phone, text, settings)
            except Exception as exc:
                logger.exception("LLM agent failed, falling back: %s", exc)
                error_text = str(exc).lower()
                if "invalid_api_key" in error_text or "incorrect api key" in error_text:
                    return (
                        "OpenAI API key geçersiz görünüyor. "
                        "platform.openai.com üzerinden yeni key oluşturup .env dosyasını güncelle, "
                        "sonra sunucuyu yeniden başlat."
                    )
                if "401" in error_text:
                    return (
                        "OpenAI kimlik doğrulaması başarısız. "
                        "API key'i kontrol edip sunucuyu yeniden başlat."
                    )

        return self._process_with_rules(text, settings)

    def _build_messages(self, phone: str, text: str) -> list[dict[str, str]]:
        history = message_store.get_conversation(phone, limit=20)
        messages: list[dict[str, str]] = []

        for message in history:
            if message.direction == MessageDirection.INCOMING:
                messages.append({"role": "user", "content": message.text})
            else:
                messages.append({"role": "assistant", "content": message.text})

        if not messages or messages[-1]["content"] != text:
            messages.append({"role": "user", "content": text})

        return messages

    async def _process_with_langchain(self, phone: str, text: str, settings) -> str:
        os.environ["OPENAI_API_KEY"] = settings.openai_api_key
        customer_phone.set(phone)

        from langchain.agents import create_agent

        prompt = (
            f"{SYSTEM_PROMPT}\n\n"
            f"Müşteri telefonu (WhatsApp): {phone}\n"
            "Rezervasyon oluştururken telefon otomatik bağlanır, tekrar sorma."
        )

        agent = create_agent(
            model=settings.llm_model,
            tools=AGENT_TOOLS,
            system_prompt=prompt,
        )

        result = await agent.ainvoke({"messages": self._build_messages(phone, text)})
        last_message = result["messages"][-1]

        content = getattr(last_message, "content", None)
        if isinstance(content, str) and content.strip():
            return content.strip()

        content_blocks = getattr(last_message, "content_blocks", None)
        if content_blocks:
            parts: list[str] = []
            for block in content_blocks:
                if isinstance(block, dict) and block.get("type") == "text":
                    parts.append(block.get("text", ""))
                elif hasattr(block, "text"):
                    parts.append(block.text)
            joined = "\n".join(part for part in parts if part).strip()
            if joined:
                return joined

        return "Mesajını aldım, şu an cevap üretemedim."

    def _process_with_rules(self, text: str, settings) -> str:
        lowered = text.lower().strip()

        if any(word in lowered for word in ("merhaba", "selam", "hey", "hi")):
            return (
                "Merhaba! Restoran rezervasyon asistanıyım. "
                "10 masamız var. Rezervasyon için tarih, saat, kişi sayısı ve adınızı yazabilirsiniz."
            )

        if "rezervasyon" in lowered or "masa" in lowered:
            return (
                "Rezervasyon için şu bilgileri paylaşın:\n"
                "• Ad soyad\n"
                "• Tarih (ör. 2026-05-22)\n"
                "• Saat (ör. 20:00)\n"
                "• Kişi sayısı"
            )

        if "yardım" in lowered or "help" in lowered:
            return (
                "Rezervasyon oluşturabilir, masaları listeleyebilir, "
                "mevcut rezervasyonlarınızı görüntüleyebilir veya iptal edebilirsiniz.\n\n"
                "Örnek: Yarın saat 20:00 için 4 kişilik rezervasyon istiyorum."
            )

        return (
            "Size nasıl yardımcı olabilirim? "
            "Rezervasyon, masa bilgisi veya mevcut rezervasyonlarınız için yazabilirsiniz."
        )


message_processor = MessageProcessor()
