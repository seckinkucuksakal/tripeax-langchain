from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class Table:
    number: int
    capacity: int
    location: str


@dataclass
class Reservation:
    id: str
    table_number: int
    guest_name: str
    guest_count: int
    phone: str
    reservation_date: date
    reservation_time: time
    created_at: datetime = field(default_factory=utc_now)

    def summary(self) -> str:
        return (
            f"Rezervasyon #{self.id}\n"
            f"Masa: {self.table_number}\n"
            f"Misafir: {self.guest_name} ({self.guest_count} kişi)\n"
            f"Tarih: {self.reservation_date.isoformat()}\n"
            f"Saat: {self.reservation_time.strftime('%H:%M')}\n"
            f"Telefon: {self.phone}"
        )
