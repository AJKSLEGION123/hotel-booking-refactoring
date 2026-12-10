from datetime import date

import pytest

from hotel_booking.constants import LoyaltyLevel, RoomType
from hotel_booking.pricing import (
    NO_PROMO,
    FixedDiscountPromo,
    FreeBreakfastPromo,
    PercentDiscountPromo,
    calculate_quote,
    long_stay_discount,
    night_price,
    promo_for,
    stay_nights,
)

MONDAY = date(2027, 3, 1)
FRIDAY = date(2027, 3, 5)
SATURDAY = date(2027, 3, 6)
SUNDAY = date(2027, 3, 7)


@pytest.mark.parametrize(
    ("room", "expected"),
    [
        (RoomType.STANDARD, 15_000),
        (RoomType.COMFORT, 22_000),
        (RoomType.LUX, 35_000),
        (RoomType.FAMILY, 28_000),
    ],
)
def test_weekday_night_costs_base_rate(room, expected):
    assert night_price(room, MONDAY) == expected


@pytest.mark.parametrize(
    ("night", "expected"),
    [(FRIDAY, 17_250), (SATURDAY, 17_250), (SUNDAY, 15_000)],
)
def test_only_friday_and_saturday_nights_get_weekend_surcharge(night, expected):
    assert night_price(RoomType.STANDARD, night) == expected


def test_season_and_weekend_surcharges_multiply_and_round_half_to_even():
    assert night_price(RoomType.LUX, date(2027, 7, 9)) == 50_312


@pytest.mark.parametrize(
    ("night", "expected"),
    [(date(2027, 5, 31), 22_000), (date(2027, 6, 1), 27_500), (date(2027, 9, 1), 22_000)],
)
def test_high_season_is_june_to_august(night, expected):
    assert night_price(RoomType.COMFORT, night) == expected


@pytest.mark.parametrize(
    ("nights", "expected"),
    [(1, 0.0), (6, 0.0), (7, 0.10), (13, 0.10), (14, 0.15), (30, 0.15)],
)
def test_long_stay_discount_boundaries(nights, expected):
    assert long_stay_discount(nights) == expected


def test_stay_nights_lists_every_night_without_check_out_day():
    assert list(stay_nights(date(2027, 2, 27), 3)) == [
        date(2027, 2, 27),
        date(2027, 2, 28),
        date(2027, 3, 1),
    ]


def test_breakfast_is_charged_per_night(make_request):
    quote = calculate_quote(make_request(check_out=date(2027, 3, 4), breakfast=True))

    assert quote.nights == 3
    assert quote.breakfast_total == 10_500
    assert quote.total == 45_000 + 10_500


@pytest.mark.parametrize(
    ("level", "expected_total"),
    [
        (LoyaltyLevel.NONE, 37_000),
        (LoyaltyLevel.SILVER, 35_150),
        (LoyaltyLevel.GOLD, 33_300),
        (LoyaltyLevel.PLATINUM, 31_450),
    ],
)
def test_loyalty_discount_applies_to_rooms_and_breakfast(make_request, level, expected_total):
    quote = calculate_quote(make_request(breakfast=True, loyalty=level))

    assert quote.total == expected_total


def test_percent_promo_takes_percentage_off():
    assert PercentDiscountPromo(rate=0.10).apply(50_000) == pytest.approx(45_000)


@pytest.mark.parametrize(
    ("total", "expected"),
    [(29_999.0, 29_999.0), (30_000.0, 25_000.0), (30_001.0, 25_001.0)],
)
def test_fixed_promo_works_only_from_threshold(total, expected):
    promo = FixedDiscountPromo(amount=5_000, min_total=30_000)

    assert promo.apply(total) == expected


def test_free_breakfast_promo_removes_only_breakfast(make_request):
    quote = calculate_quote(make_request(breakfast=True, promo="FREEBREAKFAST"))

    assert quote.breakfast_total == 0
    assert quote.room_total == 30_000
    assert quote.total == 30_000
    assert FreeBreakfastPromo().apply(30_000) == 30_000


def test_promo_for_returns_strategy_by_code():
    assert promo_for("") is NO_PROMO
    assert isinstance(promo_for("WINTER5000"), FixedDiscountPromo)
    assert isinstance(promo_for("FREEBREAKFAST"), FreeBreakfastPromo)


def test_promo_for_unknown_code_raises():
    with pytest.raises(KeyError):
        promo_for("SALE50")


def test_all_discounts_together(make_request):
    request = make_request(
        room=RoomType.LUX,
        check_in=date(2027, 7, 1),
        check_out=date(2027, 7, 15),
        breakfast=True,
        loyalty=LoyaltyLevel.PLATINUM,
        promo="WELCOME10",
    )

    quote = calculate_quote(request)

    assert (quote.nights, quote.room_total, quote.breakfast_total, quote.total) == (
        14,
        542_936,
        49_000,
        452_831,
    )
