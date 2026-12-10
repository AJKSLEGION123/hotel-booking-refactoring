import http.client
import json
import os
import socket
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOST = "127.0.0.1"
START_TIMEOUT = 15


def server_command(port, data_file):
    return [sys.executable, "-m", "hotel_booking", "--port", str(port), "--data", str(data_file)]


def free_port():
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        return sock.getsockname()[1]


@dataclass
class Response:
    status: int
    location: str | None
    text: str

    def json(self):
        return json.loads(self.text)


@dataclass
class LiveServer:
    port: int
    data_file: Path
    process: subprocess.Popen

    @property
    def url(self):
        return f"http://{HOST}:{self.port}"

    def request(self, method, path, form=None):
        body = urlencode(form) if form is not None else None
        headers = {"Content-Type": "application/x-www-form-urlencoded"} if form else {}
        conn = http.client.HTTPConnection(HOST, self.port, timeout=10)
        try:
            conn.request(method, path, body=body, headers=headers)
            resp = conn.getresponse()
            return Response(resp.status, resp.getheader("Location"), resp.read().decode("utf-8"))
        finally:
            conn.close()

    def get(self, path):
        return self.request("GET", path)

    def post(self, path, form):
        return self.request("POST", path, form)

    def quote(self, form):
        return self.get("/api/quote?" + urlencode(form))

    def bookings(self):
        return self.get("/api/bookings").json()

    def stop(self):
        if self.process.poll() is None:
            self.process.terminate()
            self.process.wait(timeout=10)


def wait_until_ready(process, port, log_file):
    deadline = time.monotonic() + START_TIMEOUT
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"сервер упал при старте: {log_file.read_text(encoding='utf-8')}")
        try:
            with socket.create_connection((HOST, port), timeout=0.2):
                return
        except OSError:
            time.sleep(0.05)
    process.kill()
    raise RuntimeError("сервер не запустился за отведённое время")


def launch_server(data_file):
    port = free_port()
    log_file = data_file.parent / f"server_{port}.log"
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONPATH": str(ROOT)}
    with log_file.open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            server_command(port, data_file),
            cwd=data_file.parent,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    wait_until_ready(process, port, log_file)
    return LiveServer(port, data_file, process)


@pytest.fixture
def server_factory():
    started = []

    def start(data_file):
        server = launch_server(data_file)
        started.append(server)
        return server

    yield start
    for server in started:
        server.stop()


@pytest.fixture
def live_server(server_factory, tmp_path):
    return server_factory(tmp_path / "bookings.json")


@pytest.fixture(scope="module")
def quote_server(tmp_path_factory):
    server = launch_server(tmp_path_factory.mktemp("quotes") / "bookings.json")
    yield server
    server.stop()
