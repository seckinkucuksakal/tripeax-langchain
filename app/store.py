from collections import defaultdict, deque
from threading import Lock

from app.models import ChatMessage

MAX_MESSAGES_PER_PHONE = 200


class MessageStore:
    def __init__(self) -> None:
        self._messages: dict[str, deque[ChatMessage]] = defaultdict(
            lambda: deque(maxlen=MAX_MESSAGES_PER_PHONE)
        )
        self._lock = Lock()

    def add(self, message: ChatMessage) -> ChatMessage:
        with self._lock:
            self._messages[message.phone].append(message)
        return message

    def get_conversation(self, phone: str, limit: int = 50) -> list[ChatMessage]:
        with self._lock:
            messages = list(self._messages.get(phone, []))
        return messages[-limit:]

    def list_phones(self) -> list[str]:
        with self._lock:
            return sorted(self._messages.keys(), reverse=True)


message_store = MessageStore()
