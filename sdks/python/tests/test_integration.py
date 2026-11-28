"""Every operation against a real server; set PRESSJET_TEST_URL and PRESSJET_TEST_API_KEY."""

import asyncio
import os
import re
import subprocess
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from conftest import load_fixture
from test_conformance import build_invoice, fixture_logo

from pressjet import APIError, AsyncClient, Client, ErrorCode, document, page, text

URL = os.environ.get("PRESSJET_TEST_URL")
KEY = os.environ.get("PRESSJET_TEST_API_KEY")

pytestmark = pytest.mark.skipif(
    not (URL and KEY), reason="PRESSJET_TEST_URL and PRESSJET_TEST_API_KEY are not set"
)

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


@pytest.fixture(scope="module")
def client() -> Iterator[Client]:
    with Client(api_key=KEY, base_url=URL) as pressjet:
        yield pressjet


@pytest.fixture(scope="module")
def invoice() -> Any:
    return build_invoice(fixture_logo(load_fixture("invoice.document.json")))


@pytest.fixture(scope="module")
def invoice_pdf(client: Client, invoice: Any) -> bytes:
    return client.generate(invoice)


def test_health(client: Client) -> None:
    health = client.health()
    assert health["status"] == "ok"
    assert isinstance(health["version"], str)


def test_info(client: Client) -> None:
    info = client.info()
    assert info["name"] == "pressjet"
    assert "generate" in info["operations"]


def test_generate(invoice_pdf: bytes) -> None:
    assert invoice_pdf.startswith(b"%PDF-")


def test_preview(client: Client, invoice: Any) -> None:
    preview = client.preview(invoice, {"scale": 0.5})
    assert preview.pdf.startswith(b"%PDF-")
    assert preview.total_pages == 2
    assert [p.page_number for p in preview.pages] == [1, 2]
    assert all(p.png.startswith(PNG_SIGNATURE) and p.width > 0 for p in preview.pages)


def test_check(client: Client, invoice: Any) -> None:
    assert client.check(invoice).ok
    report = client.check(load_fixture("defects.document.json"))
    expected = load_fixture("defects.report.json")
    assert report.ok is expected["ok"]
    assert report.page_count == expected["pageCount"]
    assert [(d.code, d.severity, d.pointer, d.page) for d in report.diagnostics] == [
        (d["code"], d["severity"], d["pointer"], d.get("page")) for d in expected["diagnostics"]
    ]
    assert report.dropped == 0


def test_draw(client: Client, invoice_pdf: bytes) -> None:
    flow = load_fixture("terms.flow.json")
    drawn = client.draw(flow)
    assert drawn.startswith(b"%PDF-")
    with_appendix = client.draw(flow, append_pdfs=[invoice_pdf])
    assert client.rasterize(with_appendix, {"scale": 0.2}).total_pages == 4


def test_merge(client: Client, invoice_pdf: bytes) -> None:
    merged = client.merge([invoice_pdf, invoice_pdf])
    assert client.rasterize(merged, {"scale": 0.2, "maximumPages": 1}).total_pages == 4


def test_rasterize(client: Client, invoice_pdf: bytes) -> None:
    raster = client.rasterize(invoice_pdf, {"scale": 0.5, "maximumPages": 1})
    assert raster.total_pages == 2
    assert len(raster.pages) == 1
    assert raster.pages[0].png.startswith(PNG_SIGNATURE)


def test_sign(client: Client, invoice_pdf: bytes, tmp_path: Path) -> None:
    signed = client.sign(
        invoice_pdf,
        name="Pressjet SDK test",
        reason="Integration test",
        signing_time=datetime.now(UTC),
    )
    assert signed.startswith(b"%PDF-")
    match = re.search(rb"/ByteRange\[0 (\d+) (\d+) (\d+)\s*\]", signed)
    assert match is not None
    start, end, tail = (int(n) for n in match.groups())
    assert end + tail == len(signed)
    assert signed[start : start + 1] == b"<" and signed[end - 1 : end] == b">"
    (tmp_path / "cms.der").write_bytes(bytes.fromhex(signed[start + 1 : end - 1].decode("ascii")))
    (tmp_path / "content").write_bytes(signed[:start] + signed[end:])
    subprocess.run(
        [
            "openssl",
            "cms",
            "-verify",
            "-binary",
            "-inform",
            "DER",
            "-in",
            "cms.der",
            "-content",
            "content",
            "-noverify",
            "-out",
            "verified",
        ],
        cwd=tmp_path,
        check=True,
        capture_output=True,
    )
    assert (tmp_path / "verified").read_bytes() == (tmp_path / "content").read_bytes()


def test_invalid_document_names_a_json_pointer(client: Client) -> None:
    unknown_style: Any = {"color": "red", "unknownKey": 1}
    broken = document(page(text("Hello", style=unknown_style)))
    with pytest.raises(APIError) as caught:
        client.generate(broken)
    error = caught.value
    assert error.code == ErrorCode.INVALID_DOCUMENT
    assert 400 <= error.status < 500
    assert error.detail is not None and "/children/" in error.detail
    assert error.request_id


def test_unauthorized() -> None:
    wrong = Client(api_key="pj_sk_wrong", base_url=URL, max_retries=0)
    with pytest.raises(APIError) as caught:
        wrong.generate(document(page(text("Hello"))))
    assert caught.value.code == ErrorCode.UNAUTHORIZED
    assert caught.value.status == 401


def test_async_generate(invoice: Any) -> None:
    async def run() -> bytes:
        async with AsyncClient(api_key=KEY, base_url=URL) as client:
            return await client.generate(invoice)

    assert asyncio.run(run()).startswith(b"%PDF-")
