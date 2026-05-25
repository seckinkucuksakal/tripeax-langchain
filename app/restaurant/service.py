from __future__ import annotations

import re
from datetime import date, datetime, time, timezone
from threading import Lock

from uuid import uuid4

from app.restaurant.models import Reservation, Table

TABLES: list[Table] = [
    Table(number=1, capacity=2, location="Pencere kenarı"),
    Table(number=2, capacity=2, location="Pencere kenarı"),
    Table(number=3, capacity=2, location="Salon"),
    Table(number=4, capacity=2, location="Salon"),
    Table(number=5, capacity=4, location="Salon"),
    Table(number=6, capacity=4, location="Salon"),
    Table(number=7, capacity=4, location="Bahçe"),
    Table(number=8, capacity=6, location="Bahçe"),
    Table(number=9, capacity=6, location="VIP köşe"),
    Table(number=10, capacity=8, location="VIP köşe"),
]

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME_PATTERN = re.compile(r"^\d{1,2}:\d{2}$")


def parse_date(value: str) -> date:
    normalized = value.strip()
    if not DATE_PATTERN.match(normalized):
        raise ValueError("Tarih YYYY-MM-DD formatında olmalı. Örnek: 2026-05-22")
    parsed = date.fromisoformat(normalized)
    if parsed < date.today():
        raise ValueError("Geçmiş bir tarih için rezervasyon yapılamaz.")
    return parsed


def parse_time(value: str) -> time:
    normalized = value.strip()
    if not TIME_PATTERN.match(normalized):
        raise ValueError("Saat HH:MM formatında olmalı. Örnek: 20:00")
    hour, minute = normalized.split(":")
    parsed = time(hour=int(hour), minute=int(minute))
    if parsed < time(11, 0) or parsed > time(23, 0):
        raise ValueError("Restoran 11:00 - 23:00 arası rezervasyon kabul eder.")
    return parsed


class RestaurantService:
    def __init__(self) -> None:
        self._reservations: dict[str, Reservation] = {}
        self._lock = Lock()

    def list_tables(self) -> list[Table]:
        return list(TABLES)

    def list_tables_info(self) -> str:
        lines = ["Restoran masaları (toplam 10):"]
        for table in TABLES:
            lines.append(
                f"- Masa {table.number}: {table.capacity} kişilik, {table.location}"
            )
        return "\n".join(lines)

    def _is_table_booked(
        self, table_number: int, reservation_date: date, reservation_time: time
    ) -> bool:
        for reservation in self._reservations.values():
            if (
                reservation.table_number == table_number
                and reservation.reservation_date == reservation_date
                and reservation.reservation_time == reservation_time
            ):
                return True
        return False

    def check_availability(
        self, reservation_date: str, reservation_time: str, guest_count: int
    ) -> str:
        parsed_date = parse_date(reservation_date)
        parsed_time = parse_time(reservation_time)

        if guest_count < 1:
            raise ValueError("Kişi sayısı en az 1 olmalı.")

        available: list[str] = []
        for table in TABLES:
            if table.capacity < guest_count:
                continue
            if self._is_table_booked(table.number, parsed_date, parsed_time):
                continue
            available.append(
                f"Masa {table.number} ({table.capacity} kişi, {table.location})"
            )

        if not available:
            return (
                f"{parsed_date.isoformat()} {parsed_time.strftime('%H:%M')} için "
                f"{guest_count} kişilik uygun masa yok."
            )

        return (
            f"{parsed_date.isoformat()} {parsed_time.strftime('%H:%M')} "
            f"{guest_count} kişi için uygun masalar:\n- "
            + "\n- ".join(available)
        )

    def _pick_table(
        self,
        guest_count: int,
        reservation_date: date,
        reservation_time: time,
        preferred_table: int | None = None,
    ) -> Table:
        if preferred_table is not None:
            table = next((t for t in TABLES if t.number == preferred_table), None)
            if table is None:
                raise ValueError(f"Masa {preferred_table} bulunamadı. Masalar: 1-10")
            if table.capacity < guest_count:
                raise ValueError(
                    f"Masa {preferred_table} en fazla {table.capacity} kişilik."
                )
            if self._is_table_booked(preferred_table, reservation_date, reservation_time):
                raise ValueError(
                    f"Masa {preferred_table} seçilen tarih ve saatte dolu."
                )
            return table

        candidates = [
            table
            for table in TABLES
            if table.capacity >= guest_count
            and not self._is_table_booked(table.number, reservation_date, reservation_time)
        ]
        if not candidates:
            raise ValueError("Uygun masa bulunamadı.")

        return min(candidates, key=lambda table: table.capacity)

    def create_reservation(
        self,
        guest_name: str,
        reservation_date: str,
        reservation_time: str,
        guest_count: int,
        phone: str,
        table_number: int | None = None,
    ) -> Reservation:
        if not guest_name.strip():
            raise ValueError("Misafir adı gerekli.")
        if not phone.strip():
            raise ValueError("Telefon numarası gerekli.")

        parsed_date = parse_date(reservation_date)
        parsed_time = parse_time(reservation_time)
        table = self._pick_table(
            guest_count, parsed_date, parsed_time, table_number
        )

        reservation = Reservation(
            id=str(uuid4())[:8].upper(),
            table_number=table.number,
            guest_name=guest_name.strip(),
            guest_count=guest_count,
            phone=phone.strip(),
            reservation_date=parsed_date,
            reservation_time=parsed_time,
            created_at=datetime.now(timezone.utc),
        )

        with self._lock:
            self._reservations[reservation.id] = reservation

        return reservation

    def get_reservation(self, reservation_id: str) -> Reservation | None:
        with self._lock:
            return self._reservations.get(reservation_id.strip().upper())

    def list_reservations_by_phone(self, phone: str) -> list[Reservation]:
        normalized = phone.strip()
        with self._lock:
            items = [
                reservation
                for reservation in self._reservations.values()
                if reservation.phone == normalized
            ]
        return sorted(
            items,
            key=lambda reservation: (
                reservation.reservation_date,
                reservation.reservation_time,
            ),
        )

    def cancel_reservation(self, reservation_id: str, phone: str) -> str:
        reservation_id = reservation_id.strip().upper()
        with self._lock:
            reservation = self._reservations.get(reservation_id)
            if reservation is None:
                raise ValueError(f"Rezervasyon {reservation_id} bulunamadı.")
            if reservation.phone != phone.strip():
                raise ValueError("Bu rezervasyon size ait değil.")
            del self._reservations[reservation_id]

        return (
            f"Rezervasyon {reservation_id} iptal edildi. "
            f"Masa {reservation.table_number} tekrar müsait."
        )

    def list_all_reservations(self) -> list[Reservation]:
        with self._lock:
            return list(self._reservations.values())


restaurant_service = RestaurantService()
