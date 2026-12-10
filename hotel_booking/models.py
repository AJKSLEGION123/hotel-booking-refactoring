from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from typing import Any, Self

from hotel_booking.constants import BookingStatus, LoyaltyLevel, RoomType


@dataclass(frozen=True, slots=True)
class BookingRequest:
    guest: str
    room: RoomType
    check_in: date
    check_out: date
    breakfast: bool = False
    loyalty: LoyaltyLevel = LoyaltyLevel.NONE
    promo: str = ""

    @property
    def nights(self) -> int:
        return (self.check_out - self.check_in).days

    def overlaps(self, other: Self) -> bool:
        return self.check_in < other.check_out and other.check_in < self.check_out


@dataclass(frozen=True, slots=True)
class PriceQuote:
    nights: int
    room_total: int
    breakfast_total: int
    total: int


@dataclass(slots=True)
class Booking:
    id: int
    request: BookingRequest
    total: int
    status: BookingStatus = BookingStatus.ACTIVE

    @property
    def is_active(self) -> bool:
        return self.status is BookingStatus.ACTIVE

    def cancel(self) -> None:
        self.status = BookingStatus.CANCELLED

    def to_record(self) -> dict[str, Any]:
        request = self.request
        return {
            "id": self.id,
            "guest": request.guest,
            "room": request.room.value,
            "check_in": request.check_in.isoformat(),
            "check_out": request.check_out.isoformat(),
            "nights": request.nights,
            "breakfast": request.breakfast,
            "loyalty": request.loyalty.value,
            "promo": request.promo,
            "total": self.total,
            "status": self.status.value,
        }

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> Self:
        request = BookingRequest(
            guest=record["guest"],
            room=RoomType(record["room"]),
            check_in=date.fromisoformat(record["check_in"]),
            check_out=date.fromisoformat(record["check_out"]),
            breakfast=bool(record["breakfast"]),
            loyalty=LoyaltyLevel(record["loyalty"]),
            promo=record["promo"],
        )
        return cls(
            id=int(record["id"]),
            request=request,
            total=int(record["total"]),
            status=BookingStatus(record["status"]),
        )
