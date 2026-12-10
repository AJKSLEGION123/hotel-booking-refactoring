import json
from collections.abc import Iterable
from pathlib import Path
from typing import Protocol

from hotel_booking.models import Booking


class StorageError(RuntimeError):
    pass


class BookingRepository(Protocol):
    def load(self) -> list[Booking]: ...

    def save(self, bookings: Iterable[Booking]) -> None: ...


class JsonBookingRepository:
    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> list[Booking]:
        if not self.path.exists():
            return []
        try:
            with self.path.open(encoding="utf-8") as file:
                records = json.load(file)
            return [Booking.from_record(record) for record in records]
        except (ValueError, KeyError, TypeError) as error:
            raise StorageError(f"Файл с бронями повреждён: {self.path}") from error

    def save(self, bookings: Iterable[Booking]) -> None:
        records = [booking.to_record() for booking in bookings]
        with self.path.open("w", encoding="utf-8") as file:
            json.dump(records, file, ensure_ascii=False, indent=2)
