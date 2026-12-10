from datetime import date

import pytest

from hotel_booking.constants import LoyaltyLevel, RoomType
from hotel_booking.models import BookingRequest
from hotel_booking.service import BookingService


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


@pytest.fixture
def make_request():
    return build_request


@pytest.fixture
def repository():
    return InMemoryRepository()


@pytest.fixture
def service(repository):
    return BookingService(repository)
