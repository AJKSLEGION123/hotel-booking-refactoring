import json
from datetime import date
from pathlib import Path

import pytest

from hotel_booking.constants import BookingStatus, LoyaltyLevel, RoomType
from hotel_booking.models import Booking
from hotel_booking.repository import JsonBookingRepository, StorageError
from tests.unit.fakes import build_request

V1_RECORD = {
    "id": 3,
    "guest": "Дамир Ахметов",
    "room": "lux",
    "check_in": "2027-07-09",
    "check_out": "2027-07-11",
    "nights": 2,
    "breakfast": False,
    "loyalty": "gold",
    "promo": "WELCOME10",
    "total": 81505,
    "status": "cancelled",
}


def test_missing_file_means_no_bookings(tmp_path: Path) -> None:
    repository = JsonBookingRepository(tmp_path / "bookings.json")

    assert repository.load() == []


def test_saved_bookings_are_loaded_back(tmp_path: Path) -> None:
    repository = JsonBookingRepository(tmp_path / "bookings.json")
    bookings = [
        Booking(id=1, request=build_request(breakfast=True), total=37_000),
        Booking(id=2, request=build_request(room=RoomType.FAMILY), total=56_000),
    ]

    repository.save(bookings)

    assert repository.load() == bookings


def test_file_written_by_v1_is_read(tmp_path: Path) -> None:
    path = tmp_path / "bookings.json"
    path.write_text(json.dumps([V1_RECORD], ensure_ascii=False), encoding="utf-8")

    [booking] = JsonBookingRepository(path).load()

    assert booking.id == 3
    assert booking.request.room is RoomType.LUX
    assert booking.request.check_in == date(2027, 7, 9)
    assert booking.request.loyalty is LoyaltyLevel.GOLD
    assert booking.status is BookingStatus.CANCELLED
    assert booking.to_record() == V1_RECORD


def test_file_keeps_cyrillic_readable(tmp_path: Path) -> None:
    path = tmp_path / "bookings.json"

    JsonBookingRepository(path).save([Booking(id=1, request=build_request(), total=30_000)])

    assert '"guest": "Алия Сапарова"' in path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "content",
    [
        "{not json",
        '[{"id": 1}]',
        json.dumps([{**V1_RECORD, "room": "penthouse"}]),
        json.dumps([{**V1_RECORD, "check_in": "09.07.2027"}]),
    ],
)
def test_broken_file_raises_storage_error(tmp_path: Path, content: str) -> None:
    path = tmp_path / "bookings.json"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(StorageError):
        JsonBookingRepository(path).load()
