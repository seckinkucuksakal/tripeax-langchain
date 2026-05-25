from dataclasses import dataclass


@dataclass
class IncomingWhatsAppMessage:
    phone: str
    text: str
    message_id: str | None = None
    message_type: str = "text"


def extract_incoming_messages(payload: dict) -> list[IncomingWhatsAppMessage]:
    messages: list[IncomingWhatsAppMessage] = []

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for raw in value.get("messages", []):
                phone = raw.get("from", "")
                message_type = raw.get("type", "text")
                text = ""

                if message_type == "text":
                    text = raw.get("text", {}).get("body", "")
                elif message_type == "button":
                    text = raw.get("button", {}).get("text", "")
                elif message_type == "interactive":
                    interactive = raw.get("interactive", {})
                    button_reply = interactive.get("button_reply", {})
                    list_reply = interactive.get("list_reply", {})
                    text = button_reply.get("title") or list_reply.get("title") or ""

                if phone and text:
                    messages.append(
                        IncomingWhatsAppMessage(
                            phone=phone,
                            text=text.strip(),
                            message_id=raw.get("id"),
                            message_type=message_type,
                        )
                    )

    return messages


def build_simulated_webhook_payload(phone: str, text: str) -> dict:
    return {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "id": "SIMULATED_ENTRY",
                "changes": [
                    {
                        "value": {
                            "messaging_product": "whatsapp",
                            "metadata": {
                                "display_phone_number": "15550001111",
                                "phone_number_id": "SIMULATED",
                            },
                            "contacts": [{"wa_id": phone}],
                            "messages": [
                                {
                                    "from": phone,
                                    "id": "wamid.simulated",
                                    "timestamp": "1710000000",
                                    "type": "text",
                                    "text": {"body": text},
                                }
                            ],
                        },
                        "field": "messages",
                    }
                ],
            }
        ],
    }
