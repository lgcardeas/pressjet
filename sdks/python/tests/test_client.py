"""Client behavior against a local fake server: requests, retries, problems and limits."""

import asyncio
import base64
import json
import socket
import time
from datetime import datetime, timedelta, timezone

import pytest
from conftest import FakeServer, Reply, problem

import pressjet
from pressjet import (
    APIError,
    AsyncClient,
    Client,
    ErrorCode,
    PressjetConnectionError,
    PressjetError,
    PressjetTimeoutError,
    ResponseTooLargeError,
    document,
    page,
    text,
)

HELLO = document(page(text("Hello")))
PDF = b"%PDF-1.7 fake"


def client_for(server: FakeServer, **options: object) -> Client:
    return Client(api_key="pj_sk_unit", base_url=server.url + "/", **options)  # type: ignore[arg-type]


def png_page(number: int) -> dict[str, object]:
    return {
        "pageNumber": number,
        "width": 10,
        "height": 20,
        "dataUrl": "data:image/png;base64," + base64.b64encode(b"png%d" % number).decode(),
    }


def test_generate_sends_the_request_and_returns_bytes(server: FakeServer) -> None:
    server.reply(Reply(200, PDF, {"Content-Type": "application/pdf"}))
    with client_for(server, headers={"X-Extra": "client"}) as client:
        assert client.generate(HELLO, headers={"X-Call": "call"}) == PDF
    [request] = server.received
    assert request.method == "POST"
    assert request.path == "/v1/generate"
    assert request.json() == {"version": 1, "layout": HELLO}
    assert request.headers["authorization"] == "Bearer pj_sk_unit"
    assert request.headers["content-type"] == "application/json"
    assert request.headers["user-agent"] == f"pressjet-python/{pressjet.__version__}"
    assert request.headers["x-extra"] == "client"
    assert request.headers["x-call"] == "call"
    assert len(request.headers["x-request-id"]) == 32


def test_html_encodes_image_attachments(server: FakeServer) -> None:
    server.reply(Reply(200, PDF))
    with client_for(server) as client:
        assert client.html("<p>Hi</p>", {"images": {"logo": b"abc"}}) == PDF
    [request] = server.received
    assert request.path == "/v1/html"
    assert request.json() == {"version": 1, "html": "<p>Hi</p>", "images": {"logo": "YWJj"}}


def test_environment_fallbacks(server: FakeServer, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PRESSJET_API_KEY", "pj_sk_env")
    monkeypatch.setenv("PRESSJET_URL", server.url)
    server.reply(Reply(200, b'{"status":"ok","version":"0.1.0"}'))
    client = Client()
    assert client.base_url == server.url
    assert client.health() == {"status": "ok", "version": "0.1.0"}
    assert server.received[0].headers["authorization"] == "Bearer pj_sk_env"
    assert server.received[0].path == "/health"


def test_default_base_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PRESSJET_URL", raising=False)
    assert Client().base_url == "http://localhost:8080"


def test_preview_decodes_pdf_and_page_images(server: FakeServer) -> None:
    answer = {
        "pdfBase64": base64.b64encode(PDF).decode(),
        "totalPages": 2,
        "pages": [png_page(1), png_page(2)],
    }
    server.reply(Reply(200, json.dumps(answer).encode()))
    preview = client_for(server).preview(HELLO, {"scale": 2})
    assert preview.pdf == PDF
    assert preview.total_pages == 2
    assert [p.png for p in preview.pages] == [b"png1", b"png2"]
    assert (preview.pages[0].page_number, preview.pages[0].width, preview.pages[0].height) == (
        1,
        10,
        20,
    )
    assert server.received[0].json()["options"] == {"scale": 2}


def test_preview_options_default_to_an_empty_object(server: FakeServer) -> None:
    server.reply(Reply(200, json.dumps({"pdfBase64": "", "totalPages": 1, "pages": []}).encode()))
    client_for(server).preview(HELLO)
    assert server.received[0].json()["options"] == {}


def test_binary_inputs_are_base64_and_strings_pass_through(server: FakeServer) -> None:
    server.reply(Reply(200, PDF), Reply(200, PDF), Reply(200, b'{"totalPages":1,"pages":[]}'))
    client = client_for(server)
    client.merge([b"\x00\x01", "data:application/pdf;base64,AAA="])
    client.draw({"commands": []}, append_pdfs=[b"\xff"])
    raster = client.rasterize(b"img", {"mimeType": "image/png"})
    merge, draw, rasterize = (r.json() for r in server.received)
    assert merge == {"version": 1, "pdfs": ["AAE=", "data:application/pdf;base64,AAA="]}
    assert draw == {"version": 1, "flow": {"commands": []}, "appendPdfs": ["/w=="]}
    assert rasterize == {"version": 1, "bytes": "aW1n", "options": {"mimeType": "image/png"}}
    assert raster.total_pages == 1


def test_draw_omits_append_pdfs_when_unset(server: FakeServer) -> None:
    server.reply(Reply(200, PDF))
    client_for(server).draw({"commands": []})
    assert "appendPdfs" not in server.received[0].json()


def test_sign_sends_rfc3339_in_utc(server: FakeServer) -> None:
    server.reply(Reply(200, PDF))
    moment = datetime(2026, 1, 2, 5, 4, 5, tzinfo=timezone(timedelta(hours=2)))
    client_for(server).sign(b"pdf", name="Ana", reason="Approval", signing_time=moment)
    assert server.received[0].json() == {
        "version": 1,
        "pdf": "cGRm",
        "signature": {"name": "Ana", "reason": "Approval", "signingTime": "2026-01-02T03:04:05Z"},
    }


def test_sign_refuses_naive_datetimes(server: FakeServer) -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        client_for(server).sign(b"pdf", name="a", reason="b", signing_time=datetime(2026, 1, 1))
    assert server.received == []


def test_problem_answers_become_api_errors(server: FakeServer) -> None:
    server.reply(
        problem(422, "invalid_document", "Invalid document", "/children/0: unknown key", "r-9")
    )
    with pytest.raises(APIError) as caught:
        client_for(server).generate(HELLO)
    error = caught.value
    assert isinstance(error, PressjetError)
    assert (error.status, error.code, error.title) == (422, "invalid_document", "Invalid document")
    assert error.code == ErrorCode.INVALID_DOCUMENT
    assert error.detail == "/children/0: unknown key"
    assert error.request_id == "r-9"
    assert error.retry_after is None
    assert (
        str(error) == "Invalid document: /children/0: unknown key (invalid_document, request r-9)"
    )
    assert len(server.received) == 1


def test_problem_without_detail_message(server: FakeServer) -> None:
    server.reply(problem(401, "unauthorized", "Unauthorized", request_id="r-1"))
    with pytest.raises(APIError, match=r"^Unauthorized \(unauthorized, request r-1\)$"):
        client_for(server).generate(HELLO)


def test_non_problem_answers_get_an_http_code(server: FakeServer) -> None:
    server.reply(Reply(500, b"<html>oops</html>", {"X-Request-Id": "hdr-1"}))
    with pytest.raises(APIError) as caught:
        client_for(server).generate(HELLO)
    assert caught.value.code == "http_500"
    assert caught.value.status == 500
    assert caught.value.title == "Internal Server Error"
    assert caught.value.request_id == "hdr-1"


def test_retries_follow_retry_after(server: FakeServer, sleeps: list[float]) -> None:
    server.reply(
        problem(429, "rate_limited", "Rate limited", headers={"Retry-After": "3"}),
        problem(503, "server_busy", "Busy", headers={"Retry-After": "1"}),
        Reply(200, PDF),
    )
    assert client_for(server).generate(HELLO) == PDF
    assert sleeps == [3.0, 1.0]
    ids = {request.headers["x-request-id"] for request in server.received}
    assert len(ids) == 3


def test_retries_back_off_with_jitter(server: FakeServer, sleeps: list[float]) -> None:
    server.reply(Reply(502, b""), Reply(504, b""), Reply(200, PDF))
    assert client_for(server).generate(HELLO) == PDF
    assert 0.375 <= sleeps[0] <= 0.625
    assert 0.75 <= sleeps[1] <= 1.25


def test_retries_stop_after_max_retries(server: FakeServer, sleeps: list[float]) -> None:
    server.reply(*(problem(503, "server_busy", "Busy") for _ in range(3)), Reply(200, PDF))
    with pytest.raises(APIError) as caught:
        client_for(server, max_retries=2).generate(HELLO)
    assert caught.value.code == "server_busy"
    assert len(server.received) == 3
    assert len(sleeps) == 2


def test_no_retry_for_other_statuses(server: FakeServer, sleeps: list[float]) -> None:
    server.reply(problem(500, "internal_error", "Internal error"), Reply(200, PDF))
    with pytest.raises(APIError):
        client_for(server).generate(HELLO)
    assert len(server.received) == 1
    assert sleeps == []


def test_retry_after_past_the_timeout_fails_at_once(
    server: FakeServer, sleeps: list[float]
) -> None:
    server.reply(problem(429, "rate_limited", "Slow down", headers={"Retry-After": "120"}))
    with pytest.raises(APIError) as caught:
        client_for(server, timeout=5).generate(HELLO)
    assert caught.value.retry_after == 120.0
    assert sleeps == []
    assert len(server.received) == 1


def test_http_date_retry_after(server: FakeServer, sleeps: list[float]) -> None:
    from email.utils import format_datetime

    later = format_datetime(datetime.now(timezone.utc) + timedelta(seconds=30), usegmt=True)
    server.reply(
        problem(503, "server_busy", "Busy", headers={"Retry-After": later}), Reply(200, PDF)
    )
    client_for(server).generate(HELLO)
    assert 25 <= sleeps[0] <= 30


def test_connection_failures_are_retried_then_raised(sleeps: list[float]) -> None:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    client = Client(base_url=f"http://127.0.0.1:{port}", max_retries=2)
    with pytest.raises(PressjetConnectionError) as caught:
        client.health()
    assert not isinstance(caught.value, PressjetTimeoutError)
    assert caught.value.__cause__ is not None
    assert len(sleeps) == 2


@pytest.mark.parametrize("status", [200, 503])
def test_partial_response_reads_obey_the_call_deadline(server: FakeServer, status: int) -> None:
    server.reply(Reply(status, b"12345678901234567890", chunk_interval=0.08))
    started = time.monotonic()
    with pytest.raises(PressjetTimeoutError):
        client_for(server).generate(HELLO, timeout=0.25)
    # A buffered read without an absolute deadline takes over 1.5 seconds here.
    assert time.monotonic() - started < 1.0
    assert len(server.received) == 1


def test_timeout_bounds_the_call(server: FakeServer) -> None:
    server.reply(Reply(200, PDF, delay=2))
    with pytest.raises(PressjetTimeoutError) as caught:
        client_for(server).generate(HELLO, timeout=0.3)
    assert caught.value.__cause__ is not None


def test_max_response_bytes_by_content_length(server: FakeServer) -> None:
    server.reply(Reply(200, b"x" * 2048))
    with pytest.raises(ResponseTooLargeError):
        client_for(server, max_response_bytes=1024).generate(HELLO)


def test_max_response_bytes_while_streaming(server: FakeServer) -> None:
    server.reply(Reply(200, b"x" * 200_000, send_length=False))
    with pytest.raises(ResponseTooLargeError):
        client_for(server, max_response_bytes=100_000).generate(HELLO)


def test_answer_within_max_response_bytes(server: FakeServer) -> None:
    server.reply(Reply(200, b"x" * 1024, send_length=False))
    assert len(client_for(server, max_response_bytes=1024).generate(HELLO)) == 1024


def test_async_client(server: FakeServer, sleeps: list[float]) -> None:
    server.reply(problem(503, "server_busy", "Busy", headers={"Retry-After": "0"}), Reply(200, PDF))

    async def run() -> bytes:
        async with AsyncClient(api_key="k", base_url=server.url) as client:
            return await client.generate(HELLO)

    assert asyncio.run(run()) == PDF
    assert len(server.received) == 2
    assert sleeps == []


def test_invalid_options() -> None:
    with pytest.raises(ValueError):
        Client(timeout=0)
    with pytest.raises(ValueError):
        Client(max_retries=-1)


def test_redirect_is_returned_without_following(server: FakeServer) -> None:
    server.reply(Reply(302, headers={"Location": "/elsewhere"}))
    with client_for(server) as client, pytest.raises(APIError) as caught:
        client.health()
    assert caught.value.status == 302
    assert len(server.received) == 1


def test_settings_repr_omits_credentials() -> None:
    from pressjet._transport import Settings

    settings = Settings("secret", "http://localhost", 10, 2, 1024, {"X-Key": "private"})
    assert "secret" not in repr(settings)
    assert "private" not in repr(settings)


@pytest.mark.parametrize("value", ["nan", "inf", "-inf"])
def test_nonfinite_retry_after_uses_backoff(value: str) -> None:
    from pressjet._transport import parse_retry_after

    assert parse_retry_after(value) is None


def test_invalid_key_is_refused_without_echoing_it() -> None:
    with Client(api_key="private-key-marker\nsecond") as client, pytest.raises(ValueError) as error:
        client.health()
    assert str(error.value) == "Invalid request header value"
