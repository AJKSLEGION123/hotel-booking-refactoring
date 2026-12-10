from collections.abc import Mapping
from datetime import date, datetime
from enum import StrEnum

from hotel_booking.constants import (
    CHECKED_VALUES,
    DATE_FORMAT,
    GUEST_NAME_MAX_LENGTH,
    GUEST_NAME_MIN_LENGTH,
    MAX_NIGHTS,
    LoyaltyLevel,
    RoomType,
)
from hotel_booking.models import BookingRequest
from hotel_booking.pricing import PROMO_CODES

GUEST_NAME_ERROR = (
    f"Укажите имя гостя (от {GUEST_NAME_MIN_LENGTH} до {GUEST_NAME_MAX_LENGTH} символов)"
)
UNKNOWN_ROOM_ERROR = "Неизвестный тип номера"
CHECK_IN_ERROR = "Неверная дата заезда"
CHECK_OUT_ERROR = "Неверная дата выезда"
DATE_ORDER_ERROR = "Дата выезда должна быть позже даты заезда"
MAX_NIGHTS_ERROR = f"Максимальный срок проживания — {MAX_NIGHTS} ночей"
UNKNOWN_LOYALTY_ERROR = "Неизвестный уровень лояльности"
UNKNOWN_PROMO_ERROR = "Промокод не найден"


class ValidationError(ValueError):
    def __init__(self, errors: list[str]) -> None:
        super().__init__("; ".join(errors))
        self.errors = errors


def field(form: Mapping[str, str], name: str) -> str:
    return form.get(name, "").strip()


def check_guest(guest: str, errors: list[str]) -> None:
    if not GUEST_NAME_MIN_LENGTH <= len(guest) <= GUEST_NAME_MAX_LENGTH:
        errors.append(GUEST_NAME_ERROR)


def parse_choice[E: StrEnum](
    kind: type[E], value: str, message: str, errors: list[str]
) -> E | None:
    try:
        return kind(value)
    except ValueError:
        errors.append(message)
        return None


def parse_date(value: str, message: str, errors: list[str]) -> date | None:
    try:
        return datetime.strptime(value, DATE_FORMAT).date()
    except ValueError:
        errors.append(message)
        return None


def check_stay_length(check_in: date | None, check_out: date | None, errors: list[str]) -> None:
    if check_in is None or check_out is None:
        return
    nights = (check_out - check_in).days
    if nights <= 0:
        errors.append(DATE_ORDER_ERROR)
    elif nights > MAX_NIGHTS:
        errors.append(MAX_NIGHTS_ERROR)


def check_promo(code: str, errors: list[str]) -> None:
    if code and code not in PROMO_CODES:
        errors.append(UNKNOWN_PROMO_ERROR)


def parse_booking_form(form: Mapping[str, str]) -> BookingRequest:
    errors: list[str] = []
    guest = field(form, "guest")
    check_guest(guest, errors)
    room = parse_choice(RoomType, field(form, "room"), UNKNOWN_ROOM_ERROR, errors)
    check_in = parse_date(field(form, "check_in"), CHECK_IN_ERROR, errors)
    check_out = parse_date(field(form, "check_out"), CHECK_OUT_ERROR, errors)
    check_stay_length(check_in, check_out, errors)
    loyalty_value = field(form, "loyalty") or LoyaltyLevel.NONE
    loyalty = parse_choice(LoyaltyLevel, loyalty_value, UNKNOWN_LOYALTY_ERROR, errors)
    promo = field(form, "promo").upper()
    check_promo(promo, errors)
    if errors or room is None or check_in is None or check_out is None or loyalty is None:
        raise ValidationError(errors)
    return BookingRequest(
        guest=guest,
        room=room,
        check_in=check_in,
        check_out=check_out,
        breakfast=field(form, "breakfast") in CHECKED_VALUES,
        loyalty=loyalty,
        promo=promo,
    )
