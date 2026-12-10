from datetime import date

import pytest

from hotel_booking.constants import BookingStatus, RoomType
from hotel_booking.models import Booking
from hotel_booking.service import (
    NO_ROOMS_ERROR,
    NOT_FOUND_ERROR,
    BookingNotFoundError,
    BookingService,
    NoAvailabilityError,
)
from tests.unit.fakes import InMemoryRepository, build_request

LUX_STAY = build_request(room=RoomType.LUX, check_in=date(2027, 3, 1), check_out=date(2027, 3, 4))


def test_booking_gets_quote_total_and_is_saved(
    service: BookingService, repository: InMemoryRepository
) -> None:
    booking = service.book(build_request(breakfast=True))

    assert booking.id == 1
    assert booking.total == 37_000
    assert booking.status is BookingStatus.ACTIVE
    assert repository.stored == [booking]
    assert repository.save_calls == 1


def test_ids_grow_one_by_one(service: BookingService) -> None:
    ids = [service.book(build_request()).id for _ in range(3)]

    assert ids == [1, 2, 3]


def test_next_id_continues_after_loaded_bookings() -> None:
    existing = Booking(id=7, request=build_request(), total=30_000)
    service = BookingService(InMemoryRepository([existing]))

    assert service.book(build_request()).id == 8


def test_last_lux_room_cannot_be_booked_on_overlapping_dates(service: BookingService) -> None:
    service.book(LUX_STAY)
    overlapping = build_request(
        room=RoomType.LUX, check_in=date(2027, 3, 3), check_out=date(2027, 3, 5)
    )

    with pytest.raises(NoAvailabilityError, match=NO_ROOMS_ERROR):
        service.book(overlapping)

    assert len(service.bookings) == 1


def test_check_out_day_can_be_check_in_of_next_guest(service: BookingService) -> None:
    service.book(LUX_STAY)
    next_guest = build_request(
        room=RoomType.LUX, check_in=date(2027, 3, 4), check_out=date(2027, 3, 6)
    )

    assert service.is_available(next_guest)
    assert service.book(next_guest).id == 2


def test_standard_type_has_three_rooms(service: BookingService) -> None:
    request = build_request(room=RoomType.STANDARD)
    for _ in range(3):
        service.book(request)

    assert service.occupied_rooms(request) == 3
    assert not service.is_available(request)
    with pytest.raises(NoAvailabilityError):
        service.book(request)


def test_cancel_frees_room_and_saves(
    service: BookingService, repository: InMemoryRepository
) -> None:
    booking = service.book(LUX_STAY)

    cancelled = service.cancel(booking.id)

    assert cancelled.status is BookingStatus.CANCELLED
    assert repository.save_calls == 2
    assert service.is_available(LUX_STAY)


@pytest.mark.parametrize("booking_id", [0, 2, -1])
def test_cancel_unknown_booking_raises(service: BookingService, booking_id: int) -> None:
    service.book(LUX_STAY)

    with pytest.raises(BookingNotFoundError, match=NOT_FOUND_ERROR):
        service.cancel(booking_id)


def test_cancel_twice_raises(service: BookingService) -> None:
    booking = service.book(LUX_STAY)
    service.cancel(booking.id)

    with pytest.raises(BookingNotFoundError):
        service.cancel(booking.id)


def test_active_revenue_ignores_cancelled_bookings(service: BookingService) -> None:
    service.book(build_request(breakfast=True))
    lux = service.book(LUX_STAY)
    service.cancel(lux.id)

    assert service.active_revenue() == 37_000


def test_bookings_property_returns_a_copy(service: BookingService) -> None:
    service.book(build_request())

    service.bookings.clear()

    assert len(service.bookings) == 1


def test_quote_does_not_save_anything(
    service: BookingService, repository: InMemoryRepository
) -> None:
    quote = service.quote(LUX_STAY)

    assert quote.total == 105_000
    assert repository.save_calls == 0
