from enum import StrEnum


class RoomType(StrEnum):
    STANDARD = "standard"
    COMFORT = "comfort"
    LUX = "lux"
    FAMILY = "family"


class LoyaltyLevel(StrEnum):
    NONE = "none"
    SILVER = "silver"
    GOLD = "gold"
    PLATINUM = "platinum"


class BookingStatus(StrEnum):
    ACTIVE = "active"
    CANCELLED = "cancelled"


NIGHTLY_RATES: dict[RoomType, int] = {
    RoomType.STANDARD: 15_000,
    RoomType.COMFORT: 22_000,
    RoomType.LUX: 35_000,
    RoomType.FAMILY: 28_000,
}

ROOMS_AVAILABLE: dict[RoomType, int] = {
    RoomType.STANDARD: 3,
    RoomType.COMFORT: 2,
    RoomType.LUX: 1,
    RoomType.FAMILY: 1,
}

ROOM_TITLES: dict[RoomType, str] = {
    RoomType.STANDARD: "Стандарт",
    RoomType.COMFORT: "Комфорт",
    RoomType.LUX: "Люкс",
    RoomType.FAMILY: "Семейный",
}

LOYALTY_DISCOUNTS: dict[LoyaltyLevel, float] = {
    LoyaltyLevel.NONE: 0.0,
    LoyaltyLevel.SILVER: 0.05,
    LoyaltyLevel.GOLD: 0.10,
    LoyaltyLevel.PLATINUM: 0.15,
}

LOYALTY_TITLES: dict[LoyaltyLevel, str] = {
    LoyaltyLevel.NONE: "Нет",
    LoyaltyLevel.SILVER: "Серебро",
    LoyaltyLevel.GOLD: "Золото",
    LoyaltyLevel.PLATINUM: "Платина",
}

STATUS_TITLES: dict[BookingStatus, str] = {
    BookingStatus.ACTIVE: "Активна",
    BookingStatus.CANCELLED: "Отменена",
}

HIGH_SEASON_MONTHS = frozenset({6, 7, 8})
HIGH_SEASON_COEFFICIENT = 1.25
FRIDAY, SATURDAY = 4, 5
WEEKEND_NIGHTS = frozenset({FRIDAY, SATURDAY})
WEEKEND_COEFFICIENT = 1.15
LONG_STAY_DISCOUNTS: tuple[tuple[int, float], ...] = ((14, 0.15), (7, 0.10))
BREAKFAST_PRICE_PER_NIGHT = 3_500

GUEST_NAME_MIN_LENGTH = 2
GUEST_NAME_MAX_LENGTH = 60
MAX_NIGHTS = 30
DATE_FORMAT = "%Y-%m-%d"
CHECKED_VALUES = frozenset({"on", "1", "true"})

CURRENCY = "₸"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
DEFAULT_DATA_FILE = "bookings.json"
