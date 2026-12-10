import json
from collections.abc import Callable, Sequence
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, ClassVar
from urllib.parse import parse_qs, urlparse

from hotel_booking.models import Booking
from hotel_booking.service import (
    NOT_FOUND_ERROR,
    BookingNotFoundError,
    BookingService,
    NoAvailabilityError,
)
from hotel_booking.validation import ValidationError, parse_booking_form
from hotel_booking.views import NOT_FOUND_PAGE, cancelled_message, created_message, render_page

type Form = dict[str, str]
type Route = Callable[[BookingHandler, Form], None]


def parse_form(query: str) -> Form:
    return {name: values[0] for name, values in parse_qs(query).items()}


def parse_booking_id(value: str) -> int:
    try:
        return int(value)
    except ValueError as error:
        raise BookingNotFoundError(NOT_FOUND_ERROR) from error


class BookingHandler(BaseHTTPRequestHandler):
    service: ClassVar[BookingService]

    def send_body(self, status: HTTPStatus, content_type: str, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status: HTTPStatus, payload: Any) -> None:
        self.send_body(status, "application/json", json.dumps(payload, ensure_ascii=False))

    def send_page(self, status: HTTPStatus, message: str = "", errors: Sequence[str] = ()) -> None:
        page = render_page(self.service.bookings, self.service.active_revenue(), message, errors)
        self.send_body(status, "text/html", page)

    def redirect(self, location: str) -> None:
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def find_created(self, raw_id: str) -> Booking | None:
        return next((b for b in self.service.bookings if str(b.id) == raw_id), None)

    def index_message(self, query: Form) -> str:
        if "created" in query:
            booking = self.find_created(query["created"])
            return created_message(booking) if booking else ""
        if "cancelled" in query:
            return cancelled_message(query["cancelled"])
        return ""

    def show_index(self, query: Form) -> None:
        self.send_page(HTTPStatus.OK, self.index_message(query))

    def show_bookings_json(self, _query: Form) -> None:
        self.send_json(HTTPStatus.OK, [booking.to_record() for booking in self.service.bookings])

    def show_quote_json(self, query: Form) -> None:
        try:
            request = parse_booking_form(query)
        except ValidationError as error:
            self.send_json(HTTPStatus.BAD_REQUEST, {"errors": error.errors})
            return
        self.send_json(HTTPStatus.OK, asdict(self.service.quote(request)))

    def create_booking(self, form: Form) -> None:
        try:
            booking = self.service.book(parse_booking_form(form))
        except ValidationError as error:
            self.send_page(HTTPStatus.BAD_REQUEST, errors=error.errors)
            return
        except NoAvailabilityError as error:
            self.send_page(HTTPStatus.BAD_REQUEST, errors=[str(error)])
            return
        self.redirect(f"/?created={booking.id}")

    def cancel_booking(self, form: Form) -> None:
        try:
            booking = self.service.cancel(parse_booking_id(form.get("booking_id", "")))
        except BookingNotFoundError as error:
            self.send_page(HTTPStatus.NOT_FOUND, errors=[str(error)])
            return
        self.redirect(f"/?cancelled={booking.id}")

    def dispatch(self, routes: dict[str, Route], path: str, form: Form) -> None:
        route = routes.get(path)
        if route is None:
            self.send_body(HTTPStatus.NOT_FOUND, "text/html", NOT_FOUND_PAGE)
            return
        route(self, form)

    GET_ROUTES: ClassVar[dict[str, Route]] = {
        "/": show_index,
        "/api/bookings": show_bookings_json,
        "/api/quote": show_quote_json,
    }
    POST_ROUTES: ClassVar[dict[str, Route]] = {
        "/book": create_booking,
        "/cancel": cancel_booking,
    }

    def do_GET(self) -> None:
        url = urlparse(self.path)
        self.dispatch(self.GET_ROUTES, url.path, parse_form(url.query))

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8")
        self.dispatch(self.POST_ROUTES, self.path, parse_form(body))


def create_server(service: BookingService, host: str, port: int) -> HTTPServer:
    handler = type("BoundBookingHandler", (BookingHandler,), {"service": service})
    return HTTPServer((host, port), handler)
