from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import date, timedelta

from hotel_booking.constants import (
    BREAKFAST_PRICE_PER_NIGHT,
    HIGH_SEASON_COEFFICIENT,
    HIGH_SEASON_MONTHS,
    LONG_STAY_DISCOUNTS,
    LOYALTY_DISCOUNTS,
    NIGHTLY_RATES,
    WEEKEND_COEFFICIENT,
    WEEKEND_NIGHTS,
    RoomType,
)
from hotel_booking.models import BookingRequest, PriceQuote


class PromoStrategy:
    def adjust_breakfast(self, breakfast_total: int) -> int:
        return breakfast_total

    def apply(self, total: float) -> float:
        return total


@dataclass(frozen=True)
class PercentDiscountPromo(PromoStrategy):
    rate: float

    def apply(self, total: float) -> float:
        return total * (1 - self.rate)


@dataclass(frozen=True)
class FixedDiscountPromo(PromoStrategy):
    amount: int
    min_total: int

    def apply(self, total: float) -> float:
        if total >= self.min_total:
            return total - self.amount
        return total


class FreeBreakfastPromo(PromoStrategy):
    def adjust_breakfast(self, breakfast_total: int) -> int:
        return 0


NO_PROMO = PromoStrategy()

PROMO_CODES: dict[str, PromoStrategy] = {
    "WELCOME10": PercentDiscountPromo(rate=0.10),
    "WINTER5000": FixedDiscountPromo(amount=5_000, min_total=30_000),
    "FREEBREAKFAST": FreeBreakfastPromo(),
}


def is_high_season(night: date) -> bool:
    return night.month in HIGH_SEASON_MONTHS


def is_weekend(night: date) -> bool:
    return night.weekday() in WEEKEND_NIGHTS


NIGHT_SURCHARGES: tuple[tuple[Callable[[date], bool], float], ...] = (
    (is_high_season, HIGH_SEASON_COEFFICIENT),
    (is_weekend, WEEKEND_COEFFICIENT),
)


def promo_for(code: str) -> PromoStrategy:
    if not code:
        return NO_PROMO
    return PROMO_CODES[code]


def stay_nights(check_in: date, nights: int) -> Iterator[date]:
    for offset in range(nights):
        yield check_in + timedelta(days=offset)


def night_price(room: RoomType, night: date) -> int:
    price: float = NIGHTLY_RATES[room]
    for applies, coefficient in NIGHT_SURCHARGES:
        if applies(night):
            price *= coefficient
    return round(price)


def long_stay_discount(nights: int) -> float:
    for min_nights, rate in LONG_STAY_DISCOUNTS:
        if nights >= min_nights:
            return rate
    return 0.0


def room_total(request: BookingRequest) -> float:
    nightly_sum = sum(
        night_price(request.room, night) for night in stay_nights(request.check_in, request.nights)
    )
    return nightly_sum * (1 - long_stay_discount(request.nights))


def breakfast_total(request: BookingRequest) -> int:
    if request.breakfast:
        return BREAKFAST_PRICE_PER_NIGHT * request.nights
    return 0


def calculate_quote(request: BookingRequest) -> PriceQuote:
    promo = promo_for(request.promo)
    rooms = room_total(request)
    breakfast = promo.adjust_breakfast(breakfast_total(request))
    total = (rooms + breakfast) * (1 - LOYALTY_DISCOUNTS[request.loyalty])
    total = promo.apply(total)
    return PriceQuote(
        nights=request.nights,
        room_total=round(rooms),
        breakfast_total=breakfast,
        total=round(total),
    )
