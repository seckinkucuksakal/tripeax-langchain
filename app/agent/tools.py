from contextvars import ContextVar

from langchain.tools import tool

from app.restaurant.service import restaurant_service

customer_phone: ContextVar[str] = ContextVar("customer_phone", default="")


@tool
def list_restaurant_tables() -> str:
    """Restorandaki 10 masanın kapasite ve konum bilgisini listeler."""
    return restaurant_service.list_tables_info()


@tool
def check_table_availability(
    reservation_date: str,
    reservation_time: str,
    guest_count: int,
) -> str:
    """Belirli tarih, saat ve kişi sayısı için müsait masaları kontrol eder.

    Args:
        reservation_date: YYYY-MM-DD formatında tarih (ör. 2026-05-22)
        reservation_time: HH:MM formatında saat (ör. 20:00)
        guest_count: Kişi sayısı
    """
    try:
        return restaurant_service.check_availability(
            reservation_date, reservation_time, guest_count
        )
    except ValueError as exc:
        return f"Hata: {exc}"


@tool
def create_restaurant_reservation(
    guest_name: str,
    reservation_date: str,
    reservation_time: str,
    guest_count: int,
    table_number: int | None = None,
) -> str:
    """Restoran için rezervasyon oluşturur. Eksik bilgi varsa önce kullanıcıdan iste.

    Args:
        guest_name: Misafir adı soyadı
        reservation_date: YYYY-MM-DD formatında tarih
        reservation_time: HH:MM formatında saat
        guest_count: Kişi sayısı
        table_number: İsteğe bağlı masa numarası (1-10). Boş bırakılırsa otomatik atanır.
    """
    phone = customer_phone.get()
    if not phone:
        return "Hata: Müşteri telefonu bulunamadı."

    try:
        reservation = restaurant_service.create_reservation(
            guest_name=guest_name,
            reservation_date=reservation_date,
            reservation_time=reservation_time,
            guest_count=guest_count,
            phone=phone,
            table_number=table_number,
        )
        return (
            "Rezervasyon başarıyla oluşturuldu!\n"
            f"{reservation.summary()}\n"
            "Sizi restoranımızda görmekten mutluluk duyarız."
        )
    except ValueError as exc:
        return f"Rezervasyon oluşturulamadı: {exc}"


@tool
def get_my_reservations() -> str:
    """Mevcut müşterinin telefon numarasına bağlı rezervasyonları listeler."""
    phone = customer_phone.get()
    if not phone:
        return "Hata: Müşteri telefonu bulunamadı."

    reservations = restaurant_service.list_reservations_by_phone(phone)
    if not reservations:
        return "Bu telefon numarasına kayıtlı aktif rezervasyon bulunamadı."

    blocks = [reservation.summary() for reservation in reservations]
    return "Rezervasyonlarınız:\n\n" + "\n\n---\n\n".join(blocks)


@tool
def cancel_restaurant_reservation(reservation_id: str) -> str:
    """Rezervasyon iptal eder. reservation_id rezervasyon kodudur."""
    phone = customer_phone.get()
    if not phone:
        return "Hata: Müşteri telefonu bulunamadı."

    try:
        return restaurant_service.cancel_reservation(reservation_id, phone)
    except ValueError as exc:
        return f"İptal edilemedi: {exc}"


AGENT_TOOLS = [
    list_restaurant_tables,
    check_table_availability,
    create_restaurant_reservation,
    get_my_reservations,
    cancel_restaurant_reservation,
]
