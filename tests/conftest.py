from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.live_server import LiveServer, ServerFactory, launch_server


@pytest.fixture
def server_factory() -> Iterator[ServerFactory]:
    started: list[LiveServer] = []

    def start(data_file: Path) -> LiveServer:
        server = launch_server(data_file)
        started.append(server)
        return server

    yield start
    for server in started:
        server.stop()


@pytest.fixture
def live_server(server_factory: ServerFactory, tmp_path: Path) -> LiveServer:
    return server_factory(tmp_path / "bookings.json")


@pytest.fixture(scope="module")
def quote_server(tmp_path_factory: pytest.TempPathFactory) -> Iterator[LiveServer]:
    server = launch_server(tmp_path_factory.mktemp("quotes") / "bookings.json")
    yield server
    server.stop()
