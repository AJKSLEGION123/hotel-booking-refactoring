from datetime import date

import pytest

from hotel_booking.constants import LoyaltyLevel, RoomType
from hotel_booking.validation import (
    CHECK_IN_ERROR,
    CHECK_OUT_ERROR,
    DATE_ORDER_ERROR,
    GUEST_NAME_ERROR,
    MAX_NIGHTS_ERROR,
    UNKNOWN_LOYALTY_ERROR,
    UNKNOWN_PROMO_ERROR,
    UNKNOWN_ROOM_ERROR,
    ValidationError,
    parse_booking_form,
)

VALID = {
    "guest": "Алия Сапарова",
    "room": "comfort",
    "check_in": "2027-03-01",
    "check_out": "2027-03-03",
}


def test_valid_form_is_normalized() -> None:
    request = parse_booking_form(
        {**VALID, "guest": "  Алия Сапарова ", "promo": " welcome10 ", "breakfast": "on"}
    )

    assert request.guest == "Алия Сапарова"
    assert request.room is RoomType.COMFORT
    assert request.check_in == date(2027, 3, 1)
    assert request.check_out == date(2027, 3, 3)
    assert request.breakfast is True
    assert request.loyalty is LoyaltyLevel.NONE
    assert request.promo == "WELCOME10"


@pytest.mark.parametrize("length", [2, 60])
def test_guest_name_length_boundaries_are_accepted(length: int) -> None:
    request = parse_booking_form({**VALID, "guest": "Ж" * length})

    assert len(request.guest) == length


@pytest.mark.parametrize("guest", ["", "   ", "Я", "Ж" * 61])
def test_guest_name_outside_limits_is_rejected(guest: str) -> None:
    with pytest.raises(ValidationError) as error:
        parse_booking_form({**VALID, "guest": guest})

    assert error.value.errors == [GUEST_NAME_ERROR]


def test_thirty_nights_is_the_maximum() -> None:
    request = parse_booking_form({**VALID, "check_out": "2027-03-31"})

    assert request.nights == 30
    with pytest.raises(ValidationError, match=MAX_NIGHTS_ERROR):
        parse_booking_form({**VALID, "check_out": "2027-04-01"})


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"room": "suite"}, UNKNOWN_ROOM_ERROR),
        ({"room": "Comfort"}, UNKNOWN_ROOM_ERROR),
        ({"check_in": "01.03.2027"}, CHECK_IN_ERROR),
        ({"check_in": "2027-02-30"}, CHECK_IN_ERROR),
        ({"check_out": ""}, CHECK_OUT_ERROR),
        ({"check_out": "2027-03-01"}, DATE_ORDER_ERROR),
        ({"check_out": "2027-02-20"}, DATE_ORDER_ERROR),
        ({"loyalty": "diamond"}, UNKNOWN_LOYALTY_ERROR),
        ({"promo": "SALE50"}, UNKNOWN_PROMO_ERROR),
    ],
)
def test_invalid_field_is_rejected(changes: dict[str, str], message: str) -> None:
    with pytest.raises(ValidationError) as error:
        parse_booking_form({**VALID, **changes})

    assert error.value.errors == [message]


def test_all_errors_are_collected_in_form_order() -> None:
    form = {
        "guest": "",
        "room": "x",
        "check_in": "x",
        "check_out": "x",
        "loyalty": "x",
        "promo": "x",
    }

    with pytest.raises(ValidationError) as error:
        parse_booking_form(form)

    assert error.value.errors == [
        GUEST_NAME_ERROR,
        UNKNOWN_ROOM_ERROR,
        CHECK_IN_ERROR,
        CHECK_OUT_ERROR,
        UNKNOWN_LOYALTY_ERROR,
        UNKNOWN_PROMO_ERROR,
    ]


def test_missing_fields_are_treated_as_empty() -> None:
    with pytest.raises(ValidationError) as error:
        parse_booking_form({})

    assert error.value.errors == [
        GUEST_NAME_ERROR,
        UNKNOWN_ROOM_ERROR,
        CHECK_IN_ERROR,
        CHECK_OUT_ERROR,
    ]


@pytest.mark.parametrize(
    ("value", "expected"),
    [("on", True), ("1", True), ("true", True), ("", False), ("yes", False), ("TRUE", False)],
)
def test_breakfast_checkbox_values(value: str, expected: bool) -> None:
    assert parse_booking_form({**VALID, "breakfast": value}).breakfast is expected
