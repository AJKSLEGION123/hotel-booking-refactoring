import json
import os
import re
import sys
import math
from datetime import datetime, timedelta
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

PORT = 8000
DATA_FILE = "bookings.json"
BOOKINGS = []
NEXT_ID = 1


def log_event(text, journal=[]):
    journal.append(text)
    print("[%d] %s" % (len(journal), text))


def load_bookings():
    global BOOKINGS, NEXT_ID
    try:
        f = open(DATA_FILE, "r", encoding="utf-8")
        BOOKINGS = json.loads(f.read())
        f.close()
    except:
        BOOKINGS = []
    NEXT_ID = 1
    for b in BOOKINGS:
        if b["id"] >= NEXT_ID:
            NEXT_ID = b["id"] + 1


def save_bookings():
    f = open(DATA_FILE, "w", encoding="utf-8")
    f.write(json.dumps(BOOKINGS, ensure_ascii=False, indent=2))
    f.close()


def money(x):
    return "{:,}".format(x).replace(",", " ") + " ₸"


def get(params, name):
    return params.get(name, [""])[0].strip()


def quote(params):
    errors = []
    guest = get(params, "guest")
    room = get(params, "room")
    loyalty = get(params, "loyalty") or "none"
    promo = get(params, "promo").upper()
    breakfast = get(params, "breakfast") in ("on", "1", "true")
    if len(guest) < 2 or len(guest) > 60:
        errors.append("Укажите имя гостя (от 2 до 60 символов)")
    if room == "standard":
        base = 15000
    elif room == "comfort":
        base = 22000
    elif room == "lux":
        base = 35000
    elif room == "family":
        base = 28000
    else:
        base = 0
        errors.append("Неизвестный тип номера")
    try:
        d1 = datetime.strptime(get(params, "check_in"), "%Y-%m-%d").date()
    except:
        d1 = None
        errors.append("Неверная дата заезда")
    try:
        d2 = datetime.strptime(get(params, "check_out"), "%Y-%m-%d").date()
    except:
        d2 = None
        errors.append("Неверная дата выезда")
    nights = 0
    if d1 and d2:
        nights = (d2 - d1).days
        if nights <= 0:
            errors.append("Дата выезда должна быть позже даты заезда")
        elif nights > 30:
            errors.append("Максимальный срок проживания — 30 ночей")
    if loyalty not in ("none", "silver", "gold", "platinum"):
        errors.append("Неизвестный уровень лояльности")
    if promo and promo not in ("WELCOME10", "WINTER5000", "FREEBREAKFAST"):
        errors.append("Промокод не найден")
    if len(errors) > 0:
        return None, errors
    room_total = 0
    for i in range(nights):
        day = d1 + timedelta(days=i)
        price = base
        if day.month in (6, 7, 8):
            price = price * 1.25
        if day.weekday() == 4 or day.weekday() == 5:
            price = price * 1.15
        room_total = room_total + round(price)
    if nights >= 14:
        room_total = room_total * 0.85
    elif nights >= 7:
        room_total = room_total * 0.9
    if breakfast and promo != "FREEBREAKFAST":
        breakfast_total = 3500 * nights
    else:
        breakfast_total = 0
    total = room_total + breakfast_total
    if loyalty == "silver":
        total = total * (1 - 0.05)
    elif loyalty == "gold":
        total = total * (1 - 0.1)
    elif loyalty == "platinum":
        total = total * (1 - 0.15)
    if promo == "WELCOME10":
        total = total * 0.9
    elif promo == "WINTER5000" and total >= 30000:
        total = total - 5000
    return {"nights": nights, "room_total": round(room_total),
            "breakfast_total": breakfast_total, "total": round(total)}, []


def make_booking(params):
    global NEXT_ID
    errors = []
    guest = get(params, "guest")
    room = get(params, "room")
    loyalty = get(params, "loyalty") or "none"
    promo = get(params, "promo").upper()
    breakfast = get(params, "breakfast") in ("on", "1", "true")
    if len(guest) < 2 or len(guest) > 60:
        errors.append("Укажите имя гостя (от 2 до 60 символов)")
    if room == "standard":
        base = 15000
    elif room == "comfort":
        base = 22000
    elif room == "lux":
        base = 35000
    elif room == "family":
        base = 28000
    else:
        base = 0
        errors.append("Неизвестный тип номера")
    try:
        d1 = datetime.strptime(get(params, "check_in"), "%Y-%m-%d").date()
    except:
        d1 = None
        errors.append("Неверная дата заезда")
    try:
        d2 = datetime.strptime(get(params, "check_out"), "%Y-%m-%d").date()
    except:
        d2 = None
        errors.append("Неверная дата выезда")
    nights = 0
    if d1 and d2:
        nights = (d2 - d1).days
        if nights <= 0:
            errors.append("Дата выезда должна быть позже даты заезда")
        elif nights > 30:
            errors.append("Максимальный срок проживания — 30 ночей")
    if loyalty not in ("none", "silver", "gold", "platinum"):
        errors.append("Неизвестный уровень лояльности")
    if promo and promo not in ("WELCOME10", "WINTER5000", "FREEBREAKFAST"):
        errors.append("Промокод не найден")
    if len(errors) > 0:
        return None, errors
    busy = 0
    for b in BOOKINGS:
        if b["room"] == room and b["status"] != "cancelled":
            b1 = datetime.strptime(b["check_in"], "%Y-%m-%d").date()
            b2 = datetime.strptime(b["check_out"], "%Y-%m-%d").date()
            if b1 < d2 and d1 < b2:
                busy = busy + 1
    if busy >= {"standard": 3, "comfort": 2, "lux": 1, "family": 1}[room]:
        return None, ["Нет свободных номеров этого типа на выбранные даты"]
    room_total = 0
    for i in range(nights):
        day = d1 + timedelta(days=i)
        price = base
        if day.month in (6, 7, 8):
            price = price * 1.25
        if day.weekday() == 4 or day.weekday() == 5:
            price = price * 1.15
        room_total = room_total + round(price)
    if nights >= 14:
        room_total = room_total * 0.85
    elif nights >= 7:
        room_total = room_total * 0.9
    if breakfast and promo != "FREEBREAKFAST":
        breakfast_total = 3500 * nights
    else:
        breakfast_total = 0
    total = room_total + breakfast_total
    if loyalty == "silver":
        total = total * (1 - 0.05)
    elif loyalty == "gold":
        total = total * (1 - 0.1)
    elif loyalty == "platinum":
        total = total * (1 - 0.15)
    if promo == "WELCOME10":
        total = total * 0.9
    elif promo == "WINTER5000" and total >= 30000:
        total = total - 5000
    booking = {"id": NEXT_ID, "guest": guest, "room": room, "check_in": str(d1), "check_out": str(d2),
               "nights": nights, "breakfast": breakfast, "loyalty": loyalty, "promo": promo,
               "total": round(total), "status": "active"}
    NEXT_ID = NEXT_ID + 1
    BOOKINGS.append(booking)
    save_bookings()
    log_event("Создана бронь №{} для {}, сумма {}".format(booking["id"], guest, booking["total"]))
    return booking, []


def render_page(message, errors=[]):
    rooms = {"standard": "Стандарт", "comfort": "Комфорт", "lux": "Люкс", "family": "Семейный"}
    html = "<!doctype html><html lang=\"ru\"><head><meta charset=\"utf-8\">"
    html += "<title>Мини-отель «Тихая гавань» — бронирование</title><style>"
    html += "body{font-family:Arial,sans-serif;max-width:960px;margin:24px auto;padding:0 16px;color:#222}"
    html += "form.booking{display:grid;grid-template-columns:200px 1fr;gap:8px 12px;max-width:520px}"
    html += "table{border-collapse:collapse;width:100%;margin-top:12px}td,th{border:1px solid #ccc;padding:6px}"
    html += ".message{background:#e6f4ea;padding:8px}.errors{background:#fdecea;padding:8px 8px 8px 28px}"
    html += "</style></head><body><h1>Мини-отель «Тихая гавань»</h1>"
    if message != "":
        html += "<p class=\"message\">%s</p>" % message
    if len(errors) > 0:
        html += "<ul class=\"errors\">"
        for e in errors:
            html += "<li>%s</li>" % e
        html += "</ul>"
    html += "<h2>Новая бронь</h2><form class=\"booking\" method=\"post\" action=\"/book\" novalidate>"
    html += "<label for=\"guest\">Имя гостя</label><input id=\"guest\" name=\"guest\">"
    html += "<label for=\"room\">Тип номера</label><select id=\"room\" name=\"room\">"
    html += "<option value=\"standard\">Стандарт — 15 000 ₸</option><option value=\"comfort\">Комфорт — 22 000 ₸</option>"
    html += "<option value=\"lux\">Люкс — 35 000 ₸</option><option value=\"family\">Семейный — 28 000 ₸</option></select>"
    html += "<label for=\"check_in\">Дата заезда</label><input type=\"date\" id=\"check_in\" name=\"check_in\">"
    html += "<label for=\"check_out\">Дата выезда</label><input type=\"date\" id=\"check_out\" name=\"check_out\">"
    html += "<label for=\"breakfast\">Завтрак (3 500 ₸ за ночь)</label><input type=\"checkbox\" id=\"breakfast\" name=\"breakfast\">"
    html += "<label for=\"loyalty\">Уровень лояльности</label><select id=\"loyalty\" name=\"loyalty\">"
    html += "<option value=\"none\">Нет</option><option value=\"silver\">Серебро</option>"
    html += "<option value=\"gold\">Золото</option><option value=\"platinum\">Платина</option></select>"
    html += "<label for=\"promo\">Промокод</label><input id=\"promo\" name=\"promo\">"
    html += "<span></span><button type=\"submit\">Забронировать</button></form>"
    html += "<h2>Брони</h2><table id=\"bookings\"><tr><th>№</th><th>Гость</th><th>Номер</th><th>Заезд</th>"
    html += "<th>Выезд</th><th>Ночей</th><th>Завтрак</th><th>Сумма</th><th>Статус</th><th></th></tr>"
    revenue = 0
    for b in BOOKINGS:
        if b["status"] == "active":
            status = "Активна"
            revenue = revenue + b["total"]
            button = "<form method=\"post\" action=\"/cancel\"><input type=\"hidden\" name=\"booking_id\" value=\"%d\">" % b["id"]
            button += "<button type=\"submit\">Отменить</button></form>"
        else:
            status = "Отменена"
            button = ""
        html += "<tr id=\"booking-%d\"><td>%d</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%d</td>" % (
            b["id"], b["id"], b["guest"], rooms[b["room"]], b["check_in"], b["check_out"], b["nights"])
        html += "<td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
            "Да" if b["breakfast"] else "Нет", money(b["total"]), status, button)
    if len(BOOKINGS) == 0:
        html += "<tr><td colspan=\"10\">Пока нет броней</td></tr>"
    html += "</table><p class=\"revenue\">Выручка по активным броням: %s</p></body></html>" % money(revenue)
    return html


class Handler(BaseHTTPRequestHandler):
    def send_html(self, code, body):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def redirect(self, location):
        self.send_response(303)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        url = urlparse(self.path)
        params = parse_qs(url.query)
        if url.path == "/":
            message = ""
            if "created" in params:
                for b in BOOKINGS:
                    if str(b["id"]) == params["created"][0]:
                        message = "Бронь №%d оформлена. К оплате: %s" % (b["id"], money(b["total"]))
            elif "cancelled" in params:
                message = "Бронь №%s отменена" % params["cancelled"][0]
            self.send_html(200, render_page(message))
        elif url.path == "/api/bookings":
            self.send_json(200, BOOKINGS)
        elif url.path == "/api/quote":
            result, errors = quote(params)
            if len(errors) > 0:
                self.send_json(400, {"errors": errors})
            else:
                self.send_json(200, result)
        else:
            self.send_html(404, "<h1>404</h1><p>Страница не найдена</p>")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        params = parse_qs(self.rfile.read(length).decode("utf-8"))
        if self.path == "/book":
            booking, errors = make_booking(params)
            if len(errors) > 0:
                self.send_html(400, render_page("", errors))
            else:
                self.redirect("/?created=%d" % booking["id"])
        elif self.path == "/cancel":
            found = False
            try:
                booking_id = int(get(params, "booking_id"))
            except:
                booking_id = -1
            for b in BOOKINGS:
                if b["id"] == booking_id and b["status"] != "cancelled":
                    b["status"] = "cancelled"
                    found = True
                    tmp = b
            if found:
                save_bookings()
                log_event("Отменена бронь №%d" % booking_id)
                self.redirect("/?cancelled=%d" % booking_id)
            else:
                self.send_html(404, render_page("", ["Бронь не найдена"]))
        else:
            self.send_html(404, "<h1>404</h1><p>Страница не найдена</p>")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        PORT = int(sys.argv[1])
    load_bookings()
    server = HTTPServer(("127.0.0.1", PORT), Handler)
    print("Сервер запущен: http://127.0.0.1:%d" % PORT)
    server.serve_forever()
