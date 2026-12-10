from pathlib import Path

import pytest

from hotel_booking.__main__ import parse_args
from hotel_booking.constants import DEFAULT_PORT
from hotel_booking.models import Booking
from hotel_booking.service import BookingNotFoundError
from hotel_booking.views import EMPTY_ROW, booking_row, format_money, render_page
from hotel_booking.web import parse_booking_id, parse_form
from tests.unit.fakes import build_request


@pytest.mark.parametrize(
    ("amount", "expected"),
    [(0, "0 ₸"), (999, "999 ₸"), (1_000, "1 000 ₸"), (1_234_567, "1 234 567 ₸")],
)
def test_format_money_groups_thousands_with_spaces(amount: int, expected: str) -> None:
    assert format_money(amount) == expected


def test_guest_name_is_escaped_in_table() -> None:
    booking = Booking(id=1, request=build_request(guest="<script>alert(1)</script>"), total=1)

    row = booking_row(booking)

    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in row
    assert "<script>" not in row


def test_message_and_errors_are_escaped() -> None:
    page = render_page([], 0, message="Бронь №<b>1</b> отменена", errors=["<i>ошибка</i>"])

    assert '<p class="message">Бронь №&lt;b&gt;1&lt;/b&gt; отменена</p>' in page
    assert "<li>&lt;i&gt;ошибка&lt;/i&gt;</li>" in page


def test_cancel_button_is_shown_only_for_active_booking() -> None:
    booking = Booking(id=5, request=build_request(), total=30_000)
    assert 'value="5"' in booking_row(booking)

    booking.cancel()

    assert "Отменить" not in booking_row(booking)
    assert "<td>Отменена</td>" in booking_row(booking)


def test_empty_list_shows_placeholder_and_zero_revenue() -> None:
    page = render_page([], 0)

    assert EMPTY_ROW in page
    assert "Выручка по активным броням: 0 ₸" in page


def test_parse_form_keeps_first_value_and_drops_blank() -> None:
    assert parse_form("guest=%D0%90%D0%BB%D0%B8%D1%8F&room=lux&room=family&promo=") == {
        "guest": "Алия",
        "room": "lux",
    }


@pytest.mark.parametrize(("value", "expected"), [("1", 1), (" 42 ", 42)])
def test_parse_booking_id_accepts_numbers(value: str, expected: int) -> None:
    assert parse_booking_id(value) == expected


@pytest.mark.parametrize("value", ["", "abc", "1.5"])
def test_parse_booking_id_rejects_garbage(value: str) -> None:
    with pytest.raises(BookingNotFoundError):
        parse_booking_id(value)


def test_command_line_defaults_and_overrides() -> None:
    defaults = parse_args([])
    custom = parse_args(["--port", "9000", "--data", "data/hotel.json", "--host", "0.0.0.0"])

    assert (defaults.host, defaults.port, defaults.data) == (
        "127.0.0.1",
        DEFAULT_PORT,
        Path("bookings.json"),
    )
    assert (custom.host, custom.port, custom.data) == ("0.0.0.0", 9000, Path("data/hotel.json"))
