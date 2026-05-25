"""Rezervasyon ve masa durumunu periyodik olarak konsola yazdirir."""

from __future__ import annotations

import os
import sys
import time
from datetime import datetime

import httpx

BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
INTERVAL_SECONDS = 5


def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def fetch_json(path: str) -> list | dict | None:
    try:
        response = httpx.get(f"{BASE_URL}{path}", timeout=10)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as exc:
        print(f"Hata ({path}): {exc}")
        return None


def print_tables(tables: list | None) -> None:
    print("Masalar")
    print("-" * 72)
    if not tables:
        print("Veri alinamadi. DEBUG=true ve sunucunun calistigindan emin olun.")
        return

    print(f"{'Masa':<6} {'Kapasite':<10} {'Konum':<30}")
    print("-" * 72)
    for table in tables:
        print(
            f"{table['number']:<6} "
            f"{table['capacity']} kisi{'':<3} "
            f"{table['location']:<30}"
        )
    print(f"\nToplam: {len(tables)} masa")


def print_reservations(reservations: list | None) -> None:
    print("\nRezervasyonlar")
    print("-" * 72)
    if not reservations:
        print("Aktif rezervasyon yok.")
        return

    print(
        f"{'Kod':<10} {'Masa':<6} {'Misafir':<18} {'Kisi':<6} "
        f"{'Tarih':<12} {'Saat':<8} {'Telefon'}"
    )
    print("-" * 72)
    for item in reservations:
        print(
            f"{item['id']:<10} "
            f"{item['table_number']:<6} "
            f"{item['guest_name'][:18]:<18} "
            f"{item['guest_count']:<6} "
            f"{item['date']:<12} "
            f"{item['time']:<8} "
            f"{item['phone']}"
        )
    print(f"\nToplam: {len(reservations)} rezervasyon")


def render_once() -> None:
    clear_screen()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print("=" * 72)
    print("Rezervasyon Monitörü")
    print(f"API: {BASE_URL} | {now} | {INTERVAL_SECONDS}s aralik")
    print("=" * 72)

    print_tables(fetch_json("/api/restaurant/tables"))
    print_reservations(fetch_json("/api/restaurant/reservations"))
    print("\nDurdurmak icin Ctrl+C")


def main() -> None:
    print(f"Monitör baslatiliyor: {BASE_URL}")
    try:
        while True:
            render_once()
            time.sleep(INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("\nDurduruldu.")
        sys.exit(0)


if __name__ == "__main__":
    main()
