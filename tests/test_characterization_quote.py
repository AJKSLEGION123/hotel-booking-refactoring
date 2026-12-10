import pytest

from tests.live_server import LiveServer

GUEST = "Алия Сапарова"

QUOTE_CASES = [
    pytest.param(
        {"room": "standard", "check_in": "2027-03-01", "check_out": "2027-03-03"},
        {"nights": 2, "room_total": 30000, "breakfast_total": 0, "total": 30000},
        id="standard-weekdays",
    ),
    pytest.param(
        {"room": "standard", "check_in": "2027-03-05", "check_out": "2027-03-08"},
        {"nights": 3, "room_total": 49500, "breakfast_total": 0, "total": 49500},
        id="friday-and-saturday-nights",
    ),
    pytest.param(
        {"room": "comfort", "check_in": "2027-07-05", "check_out": "2027-07-07"},
        {"nights": 2, "room_total": 55000, "breakfast_total": 0, "total": 55000},
        id="high-season",
    ),
    pytest.param(
        {"room": "lux", "check_in": "2027-07-09", "check_out": "2027-07-11"},
        {"nights": 2, "room_total": 100624, "breakfast_total": 0, "total": 100624},
        id="season-and-weekend-rounding",
    ),
    pytest.param(
        {"room": "family", "check_in": "2027-03-01", "check_out": "2027-03-07"},
        {"nights": 6, "room_total": 176400, "breakfast_total": 0, "total": 176400},
        id="six-nights-no-discount",
    ),
    pytest.param(
        {"room": "family", "check_in": "2027-03-01", "check_out": "2027-03-08"},
        {"nights": 7, "room_total": 183960, "breakfast_total": 0, "total": 183960},
        id="seven-nights-discount",
    ),
    pytest.param(
        {"room": "standard", "check_in": "2027-03-01", "check_out": "2027-03-14"},
        {"nights": 13, "room_total": 183600, "breakfast_total": 0, "total": 183600},
        id="thirteen-nights",
    ),
    pytest.param(
        {"room": "standard", "check_in": "2027-03-01", "check_out": "2027-03-15"},
        {"nights": 14, "room_total": 186150, "breakfast_total": 0, "total": 186150},
        id="fourteen-nights-discount",
    ),
    pytest.param(
        {"room": "comfort", "check_in": "2027-03-01", "check_out": "2027-03-31"},
        {"nights": 30, "room_total": 583440, "breakfast_total": 0, "total": 583440},
        id="thirty-nights-maximum",
    ),
    pytest.param(
        {
            "room": "standard",
            "check_in": "2027-03-01",
            "check_out": "2027-03-03",
            "breakfast": "on",
        },
        {"nights": 2, "room_total": 30000, "breakfast_total": 7000, "total": 37000},
        id="breakfast",
    ),
    pytest.param(
        {
            "room": "standard",
            "check_in": "2027-03-01",
            "check_out": "2027-03-03",
            "breakfast": "on",
            "loyalty": "silver",
        },
        {"nights": 2, "room_total": 30000, "breakfast_total": 7000, "total": 35150},
        id="loyalty-silver",
    ),
    pytest.param(
        {
            "room": "standard",
            "check_in": "2027-03-01",
            "check_out": "2027-03-03",
            "breakfast": "on",
            "loyalty": "gold",
        },
        {"nights": 2, "room_total": 30000, "breakfast_total": 7000, "total": 33300},
        id="loyalty-gold",
    ),
    pytest.param(
        {
            "room": "standard",
            "check_in": "2027-03-01",
            "check_out": "2027-03-03",
            "breakfast": "on",
            "loyalty": "platinum",
        },
        {"nights": 2, "room_total": 30000, "breakfast_total": 7000, "total": 31450},
        id="loyalty-platinum",
    ),
    pytest.param(
        {
            "room": "standard",
            "check_in": "2027-03-01",
            "check_out": "2027-03-03",
            "breakfast": "on",
            "promo": "WELCOME10",
        },
        {"nights": 2, "room_total": 30000, "breakfast_total": 7000, "total": 33300},
        id="promo-welcome10",
    ),
    pytest.param(
        {
            "room": "standard",
            "check_in": "2027-03-01",
            "check_out": "2027-03-03",
            "breakfast": "on",
            "promo": " welcome10 ",
        },
        {"nights": 2, "room_total": 30000, "breakfast_total": 7000, "total": 33300},
        id="promo-lowercase-with-spaces",
    ),
    pytest.param(
        {
            "room": "standard",
            "check_in": "2027-03-01",
            "check_out": "2027-03-03",
            "promo": "WINTER5000",
        },
        {"nights": 2, "room_total": 30000, "breakfast_total": 0, "total": 25000},
        id="promo-winter5000-at-threshold",
    ),
    pytest.param(
        {
            "room": "standard",
            "check_in": "2027-03-01",
            "check_out": "2027-03-02",
            "promo": "WINTER5000",
        },
        {"nights": 1, "room_total": 15000, "breakfast_total": 0, "total": 15000},
        id="promo-winter5000-below-threshold",
    ),
    pytest.param(
        {
            "room": "standard",
            "check_in": "2027-03-01",
            "check_out": "2027-03-03",
            "breakfast": "on",
            "promo": "FREEBREAKFAST",
        },
        {"nights": 2, "room_total": 30000, "breakfast_total": 0, "total": 30000},
        id="promo-free-breakfast",
    ),
    pytest.param(
        {
            "room": "lux",
            "check_in": "2027-07-01",
            "check_out": "2027-07-15",
            "breakfast": "on",
            "loyalty": "platinum",
            "promo": "WELCOME10",
        },
        {"nights": 14, "room_total": 542936, "breakfast_total": 49000, "total": 452831},
        id="everything-together",
    ),
    pytest.param(
        {
            "room": "family",
            "check_in": "2027-08-30",
            "check_out": "2027-09-02",
            "loyalty": "silver",
            "promo": "WINTER5000",
        },
        {"nights": 3, "room_total": 98000, "breakfast_total": 0, "total": 88100},
        id="season-ends-inside-stay",
    ),
]

NAME_ERROR = "Укажите имя гостя (от 2 до 60 символов)"

ERROR_CASES = [
    pytest.param({"guest": ""}, [NAME_ERROR], id="empty-name"),
    pytest.param({"guest": "   "}, [NAME_ERROR], id="spaces-only-name"),
    pytest.param({"guest": "Я"}, [NAME_ERROR], id="one-letter-name"),
    pytest.param({"guest": "Ж" * 61}, [NAME_ERROR], id="name-61-chars"),
    pytest.param({"room": "suite"}, ["Неизвестный тип номера"], id="unknown-room"),
    pytest.param({"check_in": "01.03.2027"}, ["Неверная дата заезда"], id="bad-check-in"),
    pytest.param({"check_out": ""}, ["Неверная дата выезда"], id="missing-check-out"),
    pytest.param(
        {"check_out": "2027-03-01"},
        ["Дата выезда должна быть позже даты заезда"],
        id="same-day",
    ),
    pytest.param(
        {"check_out": "2027-02-27"},
        ["Дата выезда должна быть позже даты заезда"],
        id="check-out-before-check-in",
    ),
    pytest.param(
        {"check_out": "2027-04-01"},
        ["Максимальный срок проживания — 30 ночей"],
        id="thirty-one-nights",
    ),
    pytest.param({"loyalty": "vip"}, ["Неизвестный уровень лояльности"], id="unknown-loyalty"),
    pytest.param({"promo": "SALE50"}, ["Промокод не найден"], id="unknown-promo"),
]

VALID_FORM = {
    "guest": GUEST,
    "room": "standard",
    "check_in": "2027-03-01",
    "check_out": "2027-03-03",
}


@pytest.mark.parametrize(("form", "expected"), QUOTE_CASES)
def test_quote_matches_v1(
    quote_server: LiveServer, form: dict[str, str], expected: dict[str, int]
) -> None:
    response = quote_server.quote({"guest": GUEST, **form})

    assert response.status == 200
    assert response.json() == expected


@pytest.mark.parametrize(("changes", "errors"), ERROR_CASES)
def test_quote_rejects_invalid_form(
    quote_server: LiveServer, changes: dict[str, str], errors: list[str]
) -> None:
    response = quote_server.quote({**VALID_FORM, **changes})

    assert response.status == 400
    assert response.json() == {"errors": errors}


def test_quote_reports_all_errors_in_order(quote_server: LiveServer) -> None:
    response = quote_server.quote(
        {
            "guest": "A",
            "room": "penthouse",
            "check_in": "завтра",
            "check_out": "2027-13-01",
            "loyalty": "diamond",
            "promo": "FREE",
        }
    )

    assert response.status == 400
    assert response.json() == {
        "errors": [
            NAME_ERROR,
            "Неизвестный тип номера",
            "Неверная дата заезда",
            "Неверная дата выезда",
            "Неизвестный уровень лояльности",
            "Промокод не найден",
        ]
    }


def test_quote_does_not_create_booking(quote_server: LiveServer) -> None:
    quote_server.quote(VALID_FORM)

    assert quote_server.bookings() == []
