from playwright.sync_api import Page, expect

from tests.live_server import LiveServer


def fill_booking_form(page: Page, guest: str) -> None:
    page.get_by_label("Имя гостя").fill(guest)
    page.get_by_label("Тип номера").select_option("comfort")
    page.get_by_label("Дата заезда").fill("2027-03-01")
    page.get_by_label("Дата выезда").fill("2027-03-03")
    page.get_by_label("Завтрак").check()
    page.get_by_label("Уровень лояльности").select_option("gold")
    page.get_by_label("Промокод").fill("WELCOME10")


def test_guest_books_room_through_form(page: Page, live_server: LiveServer) -> None:
    page.goto(live_server.url)

    fill_booking_form(page, "Алия Сапарова")
    page.get_by_role("button", name="Забронировать").click()

    expect(page.locator(".message")).to_have_text("Бронь №1 оформлена. К оплате: 41 310 ₸")
    row = page.locator("#booking-1")
    expect(row).to_contain_text("Алия Сапарова")
    expect(row).to_contain_text("Комфорт")
    expect(row).to_contain_text("41 310 ₸")
    expect(row).to_contain_text("Активна")
    expect(page.locator(".revenue")).to_have_text("Выручка по активным броням: 41 310 ₸")


def test_guest_cancels_booking(page: Page, live_server: LiveServer) -> None:
    page.goto(live_server.url)
    fill_booking_form(page, "Дамир Ахметов")
    page.get_by_role("button", name="Забронировать").click()

    page.locator("#booking-1").get_by_role("button", name="Отменить").click()

    expect(page.locator(".message")).to_have_text("Бронь №1 отменена")
    row = page.locator("#booking-1")
    expect(row).to_contain_text("Отменена")
    expect(row.get_by_role("button", name="Отменить")).to_have_count(0)
    expect(page.locator(".revenue")).to_have_text("Выручка по активным броням: 0 ₸")


def test_form_shows_validation_errors(page: Page, live_server: LiveServer) -> None:
    page.goto(live_server.url)

    page.get_by_label("Дата заезда").fill("2027-03-05")
    page.get_by_label("Дата выезда").fill("2027-03-01")
    page.get_by_role("button", name="Забронировать").click()

    errors = page.locator(".errors li")
    expect(errors).to_have_text(
        ["Укажите имя гостя (от 2 до 60 символов)", "Дата выезда должна быть позже даты заезда"]
    )
    expect(page.locator("#bookings")).to_contain_text("Пока нет броней")
