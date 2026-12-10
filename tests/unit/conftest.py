import pytest

from hotel_booking.service import BookingService
from tests.unit.fakes import InMemoryRepository, RequestFactory, build_request


@pytest.fixture
def make_request() -> RequestFactory:
    return build_request


@pytest.fixture
def repository() -> InMemoryRepository:
    return InMemoryRepository()


@pytest.fixture
def service(repository: InMemoryRepository) -> BookingService:
    return BookingService(repository)
