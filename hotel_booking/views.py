from collections.abc import Sequence
from html import escape

from hotel_booking.constants import (
    BREAKFAST_PRICE_PER_NIGHT,
    CURRENCY,
    LOYALTY_TITLES,
    NIGHTLY_RATES,
    ROOM_TITLES,
    STATUS_TITLES,
)
from hotel_booking.models import Booking

HOTEL_NAME = "Мини-отель «Тихая гавань»"
STYLE = (
    "body{font-family:Arial,sans-serif;max-width:960px;margin:24px auto;padding:0 16px;color:#222}"
    "form.booking{display:grid;grid-template-columns:200px 1fr;gap:8px 12px;max-width:520px}"
    "table{border-collapse:collapse;width:100%;margin-top:12px}"
    "td,th{border:1px solid #ccc;padding:6px}"
    ".message{background:#e6f4ea;padding:8px}"
    ".errors{background:#fdecea;padding:8px 8px 8px 28px}"
)
TABLE_HEADERS = ("№", "Гость", "Номер", "Заезд", "Выезд", "Ночей", "Завтрак", "Сумма", "Статус", "")
EMPTY_ROW = f'<tr><td colspan="{len(TABLE_HEADERS)}">Пока нет броней</td></tr>'
NOT_FOUND_PAGE = "<h1>404</h1><p>Страница не найдена</p>"


def format_money(amount: int) -> str:
    return f"{amount:,}".replace(",", " ") + f" {CURRENCY}"


def created_message(booking: Booking) -> str:
    return f"Бронь №{booking.id} оформлена. К оплате: {format_money(booking.total)}"


def cancelled_message(booking_id: str) -> str:
    return f"Бронь №{booking_id} отменена"


def select_options(items: dict[str, str]) -> str:
    return "".join(f'<option value="{value}">{label}</option>' for value, label in items.items())


def booking_form() -> str:
    rooms = select_options(
        {
            room.value: f"{title} — {format_money(NIGHTLY_RATES[room])}"
            for room, title in ROOM_TITLES.items()
        }
    )
    levels = select_options({level.value: title for level, title in LOYALTY_TITLES.items()})
    breakfast = f"Завтрак ({format_money(BREAKFAST_PRICE_PER_NIGHT)} за ночь)"
    return (
        '<h2>Новая бронь</h2><form class="booking" method="post" action="/book" novalidate>'
        '<label for="guest">Имя гостя</label><input id="guest" name="guest">'
        f'<label for="room">Тип номера</label><select id="room" name="room">{rooms}</select>'
        '<label for="check_in">Дата заезда</label>'
        '<input type="date" id="check_in" name="check_in">'
        '<label for="check_out">Дата выезда</label>'
        '<input type="date" id="check_out" name="check_out">'
        f'<label for="breakfast">{breakfast}</label>'
        '<input type="checkbox" id="breakfast" name="breakfast">'
        '<label for="loyalty">Уровень лояльности</label>'
        f'<select id="loyalty" name="loyalty">{levels}</select>'
        '<label for="promo">Промокод</label><input id="promo" name="promo">'
        '<span></span><button type="submit">Забронировать</button></form>'
    )


def cancel_button(booking: Booking) -> str:
    if not booking.is_active:
        return ""
    return (
        '<form method="post" action="/cancel">'
        f'<input type="hidden" name="booking_id" value="{booking.id}">'
        '<button type="submit">Отменить</button></form>'
    )


def booking_row(booking: Booking) -> str:
    request = booking.request
    cells = (
        str(booking.id),
        escape(request.guest),
        ROOM_TITLES[request.room],
        request.check_in.isoformat(),
        request.check_out.isoformat(),
        str(request.nights),
        "Да" if request.breakfast else "Нет",
        format_money(booking.total),
        STATUS_TITLES[booking.status],
        cancel_button(booking),
    )
    return (
        f'<tr id="booking-{booking.id}">' + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>"
    )


def bookings_table(bookings: Sequence[Booking]) -> str:
    header = "".join(f"<th>{title}</th>" for title in TABLE_HEADERS)
    rows = "".join(booking_row(booking) for booking in bookings) or EMPTY_ROW
    return f'<h2>Брони</h2><table id="bookings"><tr>{header}</tr>{rows}</table>'


def render_page(
    bookings: Sequence[Booking],
    revenue: int,
    message: str = "",
    errors: Sequence[str] = (),
) -> str:
    parts = [
        '<!doctype html><html lang="ru"><head><meta charset="utf-8">',
        f"<title>{HOTEL_NAME} — бронирование</title><style>{STYLE}</style></head>",
        f"<body><h1>{HOTEL_NAME}</h1>",
    ]
    if message:
        parts.append(f'<p class="message">{escape(message)}</p>')
    if errors:
        items = "".join(f"<li>{escape(error)}</li>" for error in errors)
        parts.append(f'<ul class="errors">{items}</ul>')
    parts.append(booking_form())
    parts.append(bookings_table(bookings))
    parts.append(f'<p class="revenue">Выручка по активным броням: {format_money(revenue)}</p>')
    parts.append("</body></html>")
    return "".join(parts)
