from collections.abc import Callable, Iterable
from datetime import date

from hotel_booking.constants import LoyaltyLevel, RoomType
from hotel_booking.models import Booking, BookingRequest

type RequestFactory = Callable[..., BookingRequest]


class InMemoryRepository:
    def __init__(self, bookings: Iterable[Booking] = ()) -> None:
        self.stored = list(bookings)
        self.save_calls = 0

    def load(self) -> list[Booking]:
        return list(self.stored)

    def save(self, bookings: Iterable[Booking]) -> None:
        self.stored = list(bookings)
        self.save_calls += 1


def build_request(
    guest: str = "Алия Сапарова",
    room: RoomType = RoomType.STANDARD,
    check_in: date = date(2027, 3, 1),
    check_out: date = date(2027, 3, 3),
    breakfast: bool = False,
    loyalty: LoyaltyLevel = LoyaltyLevel.NONE,
    promo: str = "",
) -> BookingRequest:
    return BookingRequest(guest, room, check_in, check_out, breakfast, loyalty, promo)
