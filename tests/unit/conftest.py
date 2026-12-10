import pytest

from hotel_booking.service import BookingService
from tests.unit.fakes import InMemoryRepository, build_request


@pytest.fixture
def make_request():
    return build_request


@pytest.fixture
def repository():
    return InMemoryRepository()


@pytest.fixture
def service(repository):
    return BookingService(repository)
