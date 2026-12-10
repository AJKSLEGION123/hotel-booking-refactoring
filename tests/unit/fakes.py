from datetime import date

from hotel_booking.constants import LoyaltyLevel, RoomType
from hotel_booking.models import BookingRequest


class InMemoryRepository:
    def __init__(self, bookings=()):
        self.stored = list(bookings)
        self.save_calls = 0

    def load(self):
        return list(self.stored)

    def save(self, bookings):
        self.stored = list(bookings)
        self.save_calls += 1


def build_request(
    guest="Алия Сапарова",
    room=RoomType.STANDARD,
    check_in=date(2027, 3, 1),
    check_out=date(2027, 3, 3),
    breakfast=False,
    loyalty=LoyaltyLevel.NONE,
    promo="",
):
    return BookingRequest(guest, room, check_in, check_out, breakfast, loyalty, promo)
