import argparse
import logging
from collections.abc import Sequence
from pathlib import Path

from hotel_booking.constants import DEFAULT_DATA_FILE, DEFAULT_HOST, DEFAULT_PORT
from hotel_booking.repository import JsonBookingRepository
from hotel_booking.service import BookingService
from hotel_booking.web import create_server

logger = logging.getLogger("hotel_booking")


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m hotel_booking",
        description="Сервис бронирования номеров мини-отеля",
    )
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--data", type=Path, default=Path(DEFAULT_DATA_FILE))
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    service = BookingService(JsonBookingRepository(args.data))
    server = create_server(service, args.host, args.port)
    logger.info("Сервер запущен: http://%s:%d", args.host, args.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Сервер остановлен")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
