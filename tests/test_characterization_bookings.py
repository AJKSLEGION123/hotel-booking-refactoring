import json
from pathlib import Path

from tests.live_server import LiveServer, ServerFactory

FORM = {
    "guest": "Алия Сапарова",
    "room": "standard",
    "check_in": "2027-03-01",
    "check_out": "2027-03-03",
    "breakfast": "on",
}

LUX = {"guest": "Дамир Ахметов", "room": "lux", "check_in": "2027-03-01", "check_out": "2027-03-04"}

NO_ROOMS = "Нет свободных номеров этого типа на выбранные даты"


def expected_record(booking_id: int = 1) -> dict[str, object]:
    return {
        "id": booking_id,
        "guest": "Алия Сапарова",
        "room": "standard",
        "check_in": "2027-03-01",
        "check_out": "2027-03-03",
        "nights": 2,
        "breakfast": True,
        "loyalty": "none",
        "promo": "",
        "total": 37000,
        "status": "active",
    }


def test_index_page_without_bookings(live_server: LiveServer) -> None:
    response = live_server.get("/")

    assert response.status == 200
    assert "Мини-отель «Тихая гавань»" in response.text
    assert "Пока нет броней" in response.text
    assert "Выручка по активным броням: 0 ₸" in response.text


def test_booking_redirects_and_shows_message(live_server: LiveServer) -> None:
    response = live_server.post("/book", FORM)

    assert response.status == 303
    assert response.location == "/?created=1"
    page = live_server.get(response.location).text
    assert "Бронь №1 оформлена. К оплате: 37 000 ₸" in page
    assert '<tr id="booking-1">' in page
    assert "<td>Алия Сапарова</td><td>Стандарт</td>" in page
    assert "Выручка по активным броням: 37 000 ₸" in page


def test_booking_is_saved_to_json_file(live_server: LiveServer) -> None:
    live_server.post("/book", FORM)

    assert live_server.bookings() == [expected_record()]
    assert json.loads(live_server.data_file.read_text(encoding="utf-8")) == [expected_record()]


def test_booking_total_equals_quote_total(live_server: LiveServer) -> None:
    form = {**FORM, "room": "lux", "loyalty": "gold", "promo": "welcome10"}
    quote = live_server.quote(form).json()

    live_server.post("/book", form)

    booking = live_server.bookings()[0]
    assert booking["total"] == quote["total"] == 62370
    assert booking["promo"] == "WELCOME10"
    assert booking["loyalty"] == "gold"


def test_invalid_booking_shows_errors_and_saves_nothing(live_server: LiveServer) -> None:
    response = live_server.post("/book", {**FORM, "guest": "", "check_out": "2027-02-01"})

    assert response.status == 400
    assert "<li>Укажите имя гостя (от 2 до 60 символов)</li>" in response.text
    assert "<li>Дата выезда должна быть позже даты заезда</li>" in response.text
    assert live_server.bookings() == []


def test_lux_cannot_be_booked_twice_on_overlapping_dates(live_server: LiveServer) -> None:
    assert live_server.post("/book", LUX).status == 303

    response = live_server.post(
        "/book", {**LUX, "check_in": "2027-03-03", "check_out": "2027-03-05"}
    )

    assert response.status == 400
    assert f"<li>{NO_ROOMS}</li>" in response.text
    assert len(live_server.bookings()) == 1


def test_check_out_day_can_be_next_check_in(live_server: LiveServer) -> None:
    live_server.post("/book", LUX)

    response = live_server.post(
        "/book", {**LUX, "check_in": "2027-03-04", "check_out": "2027-03-06"}
    )

    assert response.status == 303
    assert response.location == "/?created=2"


def test_standard_rooms_run_out_after_three_bookings(live_server: LiveServer) -> None:
    for _ in range(3):
        assert live_server.post("/book", FORM).status == 303

    response = live_server.post("/book", FORM)

    assert response.status == 400
    assert NO_ROOMS in response.text


def test_other_room_type_is_not_affected_by_occupancy(live_server: LiveServer) -> None:
    live_server.post("/book", LUX)

    response = live_server.post("/book", {**LUX, "room": "family"})

    assert response.status == 303


def test_cancel_frees_the_room(live_server: LiveServer) -> None:
    live_server.post("/book", LUX)

    response = live_server.post("/cancel", {"booking_id": "1"})

    assert response.status == 303
    assert response.location == "/?cancelled=1"
    page = live_server.get(response.location).text
    assert "Бронь №1 отменена" in page
    assert "<td>Отменена</td>" in page
    assert "Выручка по активным броням: 0 ₸" in page
    assert live_server.bookings()[0]["status"] == "cancelled"
    assert live_server.post("/book", LUX).status == 303


def test_cancel_unknown_booking_returns_404(live_server: LiveServer) -> None:
    response = live_server.post("/cancel", {"booking_id": "42"})

    assert response.status == 404
    assert "<li>Бронь не найдена</li>" in response.text


def test_cancel_with_garbage_id_returns_404(live_server: LiveServer) -> None:
    response = live_server.post("/cancel", {"booking_id": "abc"})

    assert response.status == 404


def test_cancel_twice_returns_404(live_server: LiveServer) -> None:
    live_server.post("/book", FORM)
    live_server.post("/cancel", {"booking_id": "1"})

    response = live_server.post("/cancel", {"booking_id": "1"})

    assert response.status == 404


def test_revenue_counts_only_active_bookings(live_server: LiveServer) -> None:
    live_server.post("/book", FORM)
    live_server.post("/book", LUX)
    live_server.post("/cancel", {"booking_id": "2"})

    page = live_server.get("/").text

    assert "Выручка по активным броням: 37 000 ₸" in page


def test_bookings_survive_restart_and_ids_continue(
    server_factory: ServerFactory, tmp_path: Path
) -> None:
    data_file = tmp_path / "bookings.json"
    first = server_factory(data_file)
    first.post("/book", FORM)
    first.stop()

    second = server_factory(data_file)
    response = second.post("/book", FORM)

    assert response.location == "/?created=2"
    assert [booking["id"] for booking in second.bookings()] == [1, 2]


def test_unknown_paths_return_404(live_server: LiveServer) -> None:
    assert live_server.get("/admin").status == 404
    assert live_server.post("/delete", {"booking_id": "1"}).status == 404
