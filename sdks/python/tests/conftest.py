"""Shared test helpers: a scripted local HTTP server and the spec fixtures."""

import contextlib
import json
import threading
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Optional

import pytest

import pressjet._transport as transport

SPEC = Path(__file__).resolve().parents[3] / "spec"


@dataclass
class Reply:
    status: int = 200
    body: bytes = b""
    headers: dict[str, str] = field(default_factory=dict)
    delay: float = 0.0
    send_length: bool = True
    chunk_interval: float = 0.0


@dataclass
class Received:
    method: str
    path: str
    headers: dict[str, str]
    body: bytes

    def json(self) -> Any:
        return json.loads(self.body)


class FakeServer:
    """Answers each request with the next scripted reply and records what it received."""

    def __init__(self) -> None:
        self.replies: list[Reply] = []
        self.received: list[Received] = []
        self._lock = threading.Lock()
        fake = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.0"

            def log_message(self, format: str, *args: Any) -> None:
                pass

            def _handle(self) -> None:
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                with fake._lock:
                    fake.received.append(
                        Received(
                            self.command,
                            self.path,
                            {k.lower(): v for k, v in self.headers.items()},
                            body,
                        )
                    )
                    reply = fake.replies.pop(0) if fake.replies else Reply(500, b"no reply")
                if reply.delay:
                    time.sleep(reply.delay)
                self.send_response(reply.status)
                for name, value in reply.headers.items():
                    self.send_header(name, value)
                if reply.send_length:
                    self.send_header("Content-Length", str(len(reply.body)))
                self.end_headers()
                with contextlib.suppress(BrokenPipeError, ConnectionResetError):
                    if reply.chunk_interval:
                        for offset in range(len(reply.body)):
                            self.wfile.write(reply.body[offset : offset + 1])
                            time.sleep(reply.chunk_interval)
                    else:
                        self.wfile.write(reply.body)

            do_GET = _handle
            do_POST = _handle

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def reply(self, *replies: Reply) -> None:
        self.replies.extend(replies)

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()


def problem(
    status: int,
    code: str,
    title: str,
    detail: Optional[str] = None,
    request_id: str = "req-1",
    headers: Optional[dict[str, str]] = None,
) -> Reply:
    document: dict[str, Any] = {
        "type": f"https://pressjet.dev/errors/{code}",
        "title": title,
        "status": status,
        "code": code,
        "requestId": request_id,
    }
    if detail is not None:
        document["detail"] = detail
    return Reply(
        status,
        json.dumps(document).encode(),
        {"Content-Type": "application/problem+json", **(headers or {})},
    )


@pytest.fixture
def server() -> Iterator[FakeServer]:
    fake = FakeServer()
    yield fake
    fake.close()


@pytest.fixture
def sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Records retry waits instead of sleeping."""
    waits: list[float] = []
    monkeypatch.setattr(transport, "_sleep", waits.append)
    return waits


def load_fixture(name: str) -> Any:
    return json.loads((SPEC / "fixtures" / name).read_text(encoding="utf-8"))
