import logging

from hotel_booking.constants import ROOMS_AVAILABLE
from hotel_booking.models import Booking, BookingRequest, PriceQuote
from hotel_booking.pricing import calculate_quote
from hotel_booking.repository import BookingRepository

logger = logging.getLogger(__name__)

NO_ROOMS_ERROR = "Нет свободных номеров этого типа на выбранные даты"
NOT_FOUND_ERROR = "Бронь не найдена"


class BookingError(Exception):
    pass


class NoAvailabilityError(BookingError):
    pass


class BookingNotFoundError(BookingError):
    pass


class BookingService:
    def __init__(self, repository: BookingRepository) -> None:
        self._repository = repository
        self._bookings = repository.load()

    @property
    def bookings(self) -> list[Booking]:
        return list(self._bookings)

    def quote(self, request: BookingRequest) -> PriceQuote:
        return calculate_quote(request)

    def occupied_rooms(self, request: BookingRequest) -> int:
        return sum(
            1
            for booking in self._bookings
            if booking.is_active
            and booking.request.room == request.room
            and booking.request.overlaps(request)
        )

    def is_available(self, request: BookingRequest) -> bool:
        return self.occupied_rooms(request) < ROOMS_AVAILABLE[request.room]

    def book(self, request: BookingRequest) -> Booking:
        if not self.is_available(request):
            raise NoAvailabilityError(NO_ROOMS_ERROR)
        booking = Booking(id=self._next_id(), request=request, total=self.quote(request).total)
        self._bookings.append(booking)
        self._repository.save(self._bookings)
        logger.info("Создана бронь №%d для %s, сумма %d", booking.id, request.guest, booking.total)
        return booking

    def cancel(self, booking_id: int) -> Booking:
        booking = self.find(booking_id)
        if booking is None or not booking.is_active:
            raise BookingNotFoundError(NOT_FOUND_ERROR)
        booking.cancel()
        self._repository.save(self._bookings)
        logger.info("Отменена бронь №%d", booking_id)
        return booking

    def find(self, booking_id: int) -> Booking | None:
        return next((booking for booking in self._bookings if booking.id == booking_id), None)

    def active_revenue(self) -> int:
        return sum(booking.total for booking in self._bookings if booking.is_active)

    def _next_id(self) -> int:
        return max((booking.id for booking in self._bookings), default=0) + 1
