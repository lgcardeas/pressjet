"""The synchronous and asynchronous Pressjet clients."""

import asyncio
import base64
import binascii
import os
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from types import TracebackType
from typing import Any, Generic, Literal, TypeAlias, TypedDict, TypeVar

from ._builders import BinaryData, encode_binary
from ._errors import PressjetError
from ._transport import (
    DEFAULT_BASE_URL,
    DEFAULT_MAX_RESPONSE_BYTES,
    DEFAULT_MAX_RETRIES,
    DEFAULT_TIMEOUT,
    Response,
    Settings,
    Transport,
)
from ._types import DocumentNode, RasterOptions

API_VERSION = 1
PNG_DATA_URL_PREFIX = "data:image/png;base64,"

Document: TypeAlias = DocumentNode | Mapping[str, Any]
"""A document tree built with the builders, or the same shape as plain JSON data."""
Flow: TypeAlias = Mapping[str, Any]
"""A flow (``spec/flow.schema.json``) as plain JSON data."""
Binary: TypeAlias = BinaryData | str
"""Bytes (encoded as base64 by the SDK), or a string that is already base64 or a ``data:`` URL."""
Options: TypeAlias = RasterOptions | Mapping[str, Any]


class HtmlOptions(TypedDict, total=False):
    """Attachments and optional print profile for an HTML invoice."""

    stylesheets: Sequence[str]
    images: Mapping[str, Binary]
    omitImages: Sequence[str]
    profile: Literal["standard", "pdf-ua-1"]
    fontFamily: str


T = TypeVar("T")
S = TypeVar("S", bound="Client")
A = TypeVar("A", bound="AsyncClient")


@dataclass(frozen=True)
class PageImage:
    """One rendered page as a PNG image."""

    page_number: int
    width: int
    height: int
    png: bytes = field(repr=False)


@dataclass(frozen=True)
class Raster:
    """The answer of ``rasterize``: one image per rasterized page."""

    total_pages: int
    """Every page of the input, even when ``maximumPages`` rasterized fewer."""
    pages: list[PageImage]


@dataclass(frozen=True)
class Preview(Raster):
    """The answer of ``preview``: the PDF and one image per page."""

    pdf: bytes = field(repr=False)


class DiagnosticCode(StrEnum):
    """Every code a layout report may carry (``spec/check.schema.json``).

    ``Diagnostic.code`` is a plain ``str`` so a code added by a newer server still reads; it
    compares equal to these members.
    """

    INVALID_DOCUMENT = "invalid_document"
    """A key, type or value the format does not have; all unknown keys are listed at once."""
    LIMIT_EXCEEDED = "limit_exceeded"
    """The document passes a budget: pages, nodes or image pixels."""
    IGNORED_VALUE = "ignored_value"
    """A keyword style or a color whose value the format does not have; rendering ignores it."""
    MISSING_GLYPH = "missing_glyph"
    """Characters no embedded font can draw; they would print as boxes."""
    UNSUPPORTED_SCRIPT = "unsupported_script"
    """Right-to-left text, which is not supported yet."""
    OUTSIDE_PAGE = "outside_page"
    """A node reaches past the page edge and is cut off."""
    OVERFLOWS_PARENT = "overflows_parent"
    """A node is larger than the view that holds it and may cover what follows."""
    CRAMPED_LINES = "cramped_lines"
    """Lines are closer together than the text is tall and print over one another."""
    WORD_BROKEN = "word_broken"
    """A column is so narrow that words are split between letters."""
    SPARSE_LAST_PAGE = "sparse_last_page"
    """The last page is nearly empty."""
    STRANDED_HEADING = "stranded_heading"
    """A heading sits at the bottom of a page, apart from its content."""
    LOW_RESOLUTION_IMAGE = "low_resolution_image"
    """An image is drawn larger than its pixels allow."""


@dataclass(frozen=True)
class Diagnostic:
    """One problem in a layout report, with its place and its fix."""

    code: str
    """What kind of problem; compare with ``DiagnosticCode``."""
    severity: Literal["error", "warning"]
    """``error``: content is missing or unreadable, or the document cannot be rendered.
    ``warning``: the content is complete but the page looks wrong."""
    pointer: str
    """A JSON Pointer into the document; empty for the document itself."""
    message: str
    """What is wrong."""
    fix: str
    """What to change."""
    page: int | None = None
    """The first page the problem appears on; ``None`` for problems found before layout."""
    characters: list[str] | None = None
    """``missing_glyph``: the first distinct code points without a glyph, as ``U+XXXX``."""
    count: int | None = None
    """``missing_glyph``, ``unsupported_script``: how many characters."""
    overflow: dict[str, float] | None = None
    """``outside_page``, ``overflows_parent``: points past each edge, keyed by side."""
    lines: int | None = None
    """``word_broken``: lines that end inside a word."""
    width: float | None = None
    """``word_broken``: the width of the text, in points."""
    filled: float | None = None
    """``sparse_last_page``: the share of the page used."""
    dpi: float | None = None
    """``low_resolution_image``: pixels per inch as drawn."""
    line_height: float | None = None
    """``cramped_lines``: the distance between lines, in points."""
    font_size: float | None = None
    """``cramped_lines``: the size of the text, in points."""


@dataclass(frozen=True)
class CheckedPage:
    """One page of a checked document."""

    number: int
    width: float
    """Points."""
    height: float
    """Points."""
    filled: float
    """The share of the page's content height its flowing content reaches, from 0 to 1."""


@dataclass(frozen=True)
class Check:
    """The answer of ``check``: what is wrong with a document's layout."""

    ok: bool
    """True when no diagnostic is an error."""
    page_count: int
    """The pages the document renders to; 0 when it cannot be rendered."""
    pages: list[CheckedPage]
    diagnostics: list[Diagnostic]
    """At most 50."""
    dropped: int = 0
    """Problems found beyond the 50 listed."""

    @property
    def errors(self) -> list[Diagnostic]:
        """The diagnostics whose severity is ``error``."""
        return [diagnostic for diagnostic in self.diagnostics if diagnostic.severity == "error"]


@dataclass(frozen=True)
class _Call(Generic[T]):
    method: str
    path: str
    body: Mapping[str, Any] | None
    parse: Callable[[Response], T]


class _Operations:
    """Builds each operation's request and parses its answer; shared by both clients."""

    def __init__(
        self,
        api_key: str | None,
        base_url: str | None,
        timeout: float,
        max_retries: int,
        max_response_bytes: int,
        headers: Mapping[str, str] | None,
    ) -> None:
        if timeout <= 0:
            raise ValueError("timeout must be greater than 0")
        if max_retries < 0:
            raise ValueError("max_retries must be 0 or more")
        if max_response_bytes <= 0:
            raise ValueError("max_response_bytes must be greater than 0")
        resolved_url = base_url or os.environ.get("PRESSJET_URL") or DEFAULT_BASE_URL
        self.transport = Transport(
            Settings(
                api_key=api_key if api_key is not None else os.environ.get("PRESSJET_API_KEY"),
                base_url=resolved_url.rstrip("/"),
                timeout=timeout,
                max_retries=max_retries,
                max_response_bytes=max_response_bytes,
                headers=dict(headers or {}),
            )
        )

    @staticmethod
    def generate(document: Document) -> _Call[bytes]:
        body = {"version": API_VERSION, "layout": document}
        return _Call("POST", "/v1/generate", body, _bytes)

    @staticmethod
    def html(html: str, settings: HtmlOptions | None) -> _Call[bytes]:
        body: dict[str, Any] = dict(settings or {})
        if settings is not None and "images" in settings:
            body["images"] = {
                url: encode_binary(value) for url, value in settings["images"].items()
            }
        body.update(version=API_VERSION, html=html)
        return _Call("POST", "/v1/html", body, _bytes)

    @staticmethod
    def preview(document: Document, options: Options | None) -> _Call[Preview]:
        body = {"version": API_VERSION, "layout": document, "options": dict(options or {})}
        return _Call("POST", "/v1/preview", body, _preview)

    @staticmethod
    def check(document: Any) -> _Call[Check]:
        body = {"version": API_VERSION, "layout": document}
        return _Call("POST", "/v1/check", body, _check)

    @staticmethod
    def draw(flow: Flow, append_pdfs: Sequence[Binary] | None) -> _Call[bytes]:
        body: dict[str, Any] = {"version": API_VERSION, "flow": flow}
        if append_pdfs is not None:
            body["appendPdfs"] = [encode_binary(pdf) for pdf in append_pdfs]
        return _Call("POST", "/v1/draw", body, _bytes)

    @staticmethod
    def merge(pdfs: Sequence[Binary]) -> _Call[bytes]:
        body = {"version": API_VERSION, "pdfs": [encode_binary(pdf) for pdf in pdfs]}
        return _Call("POST", "/v1/merge", body, _bytes)

    @staticmethod
    def rasterize(data: Binary, options: Options | None) -> _Call[Raster]:
        body = {
            "version": API_VERSION,
            "bytes": encode_binary(data),
            "options": dict(options or {}),
        }
        return _Call("POST", "/v1/rasterize", body, _raster)

    @staticmethod
    def sign(pdf: Binary, name: str, reason: str, signing_time: datetime) -> _Call[bytes]:
        body = {
            "version": API_VERSION,
            "pdf": encode_binary(pdf),
            "signature": {"name": name, "reason": reason, "signingTime": rfc3339(signing_time)},
        }
        return _Call("POST", "/v1/sign", body, _bytes)

    @staticmethod
    def info() -> _Call[dict[str, Any]]:
        return _Call("GET", "/v1/info", None, _object)

    @staticmethod
    def health() -> _Call[dict[str, Any]]:
        return _Call("GET", "/health", None, _object)


class Client:
    """A Pressjet client.

    ``api_key`` falls back to ``PRESSJET_API_KEY`` and ``base_url`` to ``PRESSJET_URL``, else
    ``http://localhost:8080``. ``timeout`` (seconds) bounds a whole call including its retries.
    ``max_retries`` retries follow 429, 502, 503, 504 and connection failures. Answers larger
    than ``max_response_bytes`` raise ``ResponseTooLargeError``. ``headers`` go on every request.

    Every method also takes ``timeout`` and ``headers`` to override them for one call.
    """

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        max_response_bytes: int = DEFAULT_MAX_RESPONSE_BYTES,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        self._operations = _Operations(
            api_key, base_url, timeout, max_retries, max_response_bytes, headers
        )

    @property
    def base_url(self) -> str:
        return self._operations.transport.settings.base_url

    def _run(self, call: _Call[T], timeout: float | None, headers: Mapping[str, str] | None) -> T:
        response = self._operations.transport.send(
            call.method, call.path, call.body, timeout=timeout, headers=headers
        )
        return call.parse(response)

    def generate(
        self,
        document: Document,
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> bytes:
        """Renders a document to PDF and returns its bytes."""
        return self._run(_Operations.generate(document), timeout, headers)

    def html(
        self,
        html: str,
        settings: HtmlOptions | None = None,
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> bytes:
        """Prints populated HTML using the server's optional layout service."""
        return self._run(_Operations.html(html, settings), timeout, headers)

    def preview(
        self,
        document: Document,
        options: Options | None = None,
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> Preview:
        """Renders a document and returns the PDF with one PNG per page."""
        return self._run(_Operations.preview(document, options), timeout, headers)

    def check(
        self,
        document: Any,
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> Check:
        """Reports what is wrong with a document's layout, without rendering it.

        Every problem comes with its place as a JSON Pointer and a stated fix. A document that
        cannot be rendered is a report whose ``ok`` is false, not an error, so ``document`` may be
        any JSON value, such as one written by a model.
        """
        return self._run(_Operations.check(document), timeout, headers)

    def draw(
        self,
        flow: Flow,
        append_pdfs: Sequence[Binary] | None = None,
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> bytes:
        """Draws a flow on fixed pages, optionally followed by the pages of other PDFs."""
        return self._run(_Operations.draw(flow, append_pdfs), timeout, headers)

    def merge(
        self,
        pdfs: Sequence[Binary],
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> bytes:
        """Joins PDFs into one, in order."""
        return self._run(_Operations.merge(pdfs), timeout, headers)

    def rasterize(
        self,
        data: Binary,
        options: Options | None = None,
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> Raster:
        """Turns a PDF's pages, or an image (set ``mimeType``), into PNG images."""
        return self._run(_Operations.rasterize(data, options), timeout, headers)

    def sign(
        self,
        pdf: Binary,
        *,
        name: str,
        reason: str,
        signing_time: datetime,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> bytes:
        """Signs a PDF with the server's certificate (PAdES B-B).

        ``signing_time`` must be timezone-aware; it is sent as RFC 3339 in UTC. A naive
        ``datetime`` raises ``ValueError`` because its moment is ambiguous.
        """
        return self._run(_Operations.sign(pdf, name, reason, signing_time), timeout, headers)

    def info(
        self,
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        """What the server offers and its limits."""
        return self._run(_Operations.info(), timeout, headers)

    def health(
        self,
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        """Liveness: ``{"status": "ok", "version": ...}``."""
        return self._run(_Operations.health(), timeout, headers)

    def close(self) -> None:
        """Releases resources. Each request uses its own connection, so this holds nothing."""

    def __enter__(self: S) -> S:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()


class AsyncClient:
    """The ``asyncio`` Pressjet client, with the same options and methods as ``Client``.

    Each call runs the standard-library HTTP transport in a worker thread with
    ``asyncio.to_thread``, so it never blocks the event loop. Cancelling a call stops waiting
    for it at once; the worker thread finishes the HTTP exchange in the background, bounded by
    the timeout.
    """

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        max_response_bytes: int = DEFAULT_MAX_RESPONSE_BYTES,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        self._operations = _Operations(
            api_key, base_url, timeout, max_retries, max_response_bytes, headers
        )

    @property
    def base_url(self) -> str:
        return self._operations.transport.settings.base_url

    async def _run(
        self, call: _Call[T], timeout: float | None, headers: Mapping[str, str] | None
    ) -> T:
        response = await asyncio.to_thread(
            self._operations.transport.send,
            call.method,
            call.path,
            call.body,
            timeout=timeout,
            headers=headers,
        )
        return call.parse(response)

    async def generate(
        self,
        document: Document,
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> bytes:
        """Renders a document to PDF and returns its bytes."""
        return await self._run(_Operations.generate(document), timeout, headers)

    async def html(
        self,
        html: str,
        settings: HtmlOptions | None = None,
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> bytes:
        """Prints populated HTML using the server's optional layout service."""
        return await self._run(_Operations.html(html, settings), timeout, headers)

    async def preview(
        self,
        document: Document,
        options: Options | None = None,
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> Preview:
        """Renders a document and returns the PDF with one PNG per page."""
        return await self._run(_Operations.preview(document, options), timeout, headers)

    async def check(
        self,
        document: Any,
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> Check:
        """Reports what is wrong with a document's layout, without rendering it.

        Every problem comes with its place as a JSON Pointer and a stated fix. A document that
        cannot be rendered is a report whose ``ok`` is false, not an error, so ``document`` may be
        any JSON value, such as one written by a model.
        """
        return await self._run(_Operations.check(document), timeout, headers)

    async def draw(
        self,
        flow: Flow,
        append_pdfs: Sequence[Binary] | None = None,
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> bytes:
        """Draws a flow on fixed pages, optionally followed by the pages of other PDFs."""
        return await self._run(_Operations.draw(flow, append_pdfs), timeout, headers)

    async def merge(
        self,
        pdfs: Sequence[Binary],
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> bytes:
        """Joins PDFs into one, in order."""
        return await self._run(_Operations.merge(pdfs), timeout, headers)

    async def rasterize(
        self,
        data: Binary,
        options: Options | None = None,
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> Raster:
        """Turns a PDF's pages, or an image (set ``mimeType``), into PNG images."""
        return await self._run(_Operations.rasterize(data, options), timeout, headers)

    async def sign(
        self,
        pdf: Binary,
        *,
        name: str,
        reason: str,
        signing_time: datetime,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> bytes:
        """Signs a PDF with the server's certificate; ``signing_time`` must be timezone-aware."""
        return await self._run(_Operations.sign(pdf, name, reason, signing_time), timeout, headers)

    async def info(
        self,
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        """What the server offers and its limits."""
        return await self._run(_Operations.info(), timeout, headers)

    async def health(
        self,
        *,
        timeout: float | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        """Liveness: ``{"status": "ok", "version": ...}``."""
        return await self._run(_Operations.health(), timeout, headers)

    async def aclose(self) -> None:
        """Releases resources. Each request uses its own connection, so this holds nothing."""

    async def __aenter__(self: A) -> A:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.aclose()


def rfc3339(moment: datetime) -> str:
    """RFC 3339 in UTC, for example ``2026-01-02T03:04:05Z``. Naive datetimes are refused."""
    if moment.tzinfo is None or moment.tzinfo.utcoffset(moment) is None:
        raise ValueError(
            "signing_time must be timezone-aware, for example datetime.now(timezone.utc)"
        )
    utc = moment.astimezone(UTC)
    return utc.isoformat(timespec="microseconds" if utc.microsecond else "seconds").replace(
        "+00:00", "Z"
    )


def _bytes(response: Response) -> bytes:
    return response.body


def _object(response: Response) -> dict[str, Any]:
    value = _json(response)
    if not isinstance(value, dict):
        raise PressjetError("the server answered with JSON that is not an object")
    return value


def _raster(response: Response) -> Raster:
    value = _object(response)
    return Raster(total_pages=_int(value, "totalPages"), pages=_pages(value))


def _preview(response: Response) -> Preview:
    value = _object(response)
    pdf = value.get("pdfBase64")
    if not isinstance(pdf, str):
        raise PressjetError("the preview answer has no pdfBase64")
    return Preview(
        total_pages=_int(value, "totalPages"),
        pages=_pages(value),
        pdf=_decode_base64(pdf, "pdfBase64"),
    )


def _check(response: Response) -> Check:
    value = _object(response)
    ok, pages, diagnostics = value.get("ok"), value.get("pages"), value.get("diagnostics")
    if not isinstance(ok, bool) or not isinstance(pages, list) or not isinstance(diagnostics, list):
        raise PressjetError("the answer is not a layout report")
    dropped = value.get("dropped", 0)
    return Check(
        ok=ok,
        page_count=_int(value, "pageCount"),
        pages=[_checked_page(item) for item in pages],
        diagnostics=[_diagnostic(item) for item in diagnostics],
        dropped=dropped if isinstance(dropped, int) and not isinstance(dropped, bool) else 0,
    )


def _checked_page(item: Any) -> CheckedPage:
    if not isinstance(item, dict):
        raise PressjetError("a checked page is not an object")
    return CheckedPage(
        number=_int(item, "number"),
        width=_number(item, "width"),
        height=_number(item, "height"),
        filled=_number(item, "filled"),
    )


def _diagnostic(item: Any) -> Diagnostic:
    if not isinstance(item, dict):
        raise PressjetError("a diagnostic is not an object")
    texts = {key: item.get(key) for key in ("code", "severity", "pointer", "message", "fix")}
    if not all(isinstance(value, str) for value in texts.values()):
        raise PressjetError("a diagnostic lacks its code, severity, pointer, message or fix")
    severity = texts["severity"]
    if severity not in ("error", "warning"):
        raise PressjetError(f"a diagnostic has the unknown severity {severity!r}")
    characters = item.get("characters")
    overflow = item.get("overflow")
    return Diagnostic(
        code=str(texts["code"]),
        severity="error" if severity == "error" else "warning",
        pointer=str(texts["pointer"]),
        message=str(texts["message"]),
        fix=str(texts["fix"]),
        page=_optional_int(item.get("page")),
        characters=[c for c in characters if isinstance(c, str)]
        if isinstance(characters, list)
        else None,
        count=_optional_int(item.get("count")),
        overflow=(
            {side: float(amount) for side, amount in overflow.items() if _is_number(amount)}
            if isinstance(overflow, dict)
            else None
        ),
        lines=_optional_int(item.get("lines")),
        width=_optional_number(item.get("width")),
        filled=_optional_number(item.get("filled")),
        dpi=_optional_number(item.get("dpi")),
        line_height=_optional_number(item.get("lineHeight")),
        font_size=_optional_number(item.get("fontSize")),
    )


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _number(value: Mapping[str, Any], key: str) -> float:
    number = _optional_number(value.get(key))
    if number is None:
        raise PressjetError(f"the answer's {key} is not a number")
    return number


def _optional_number(value: Any) -> float | None:
    return float(value) if _is_number(value) else None


def _optional_int(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _pages(value: Mapping[str, Any]) -> list[PageImage]:
    pages = value.get("pages")
    if not isinstance(pages, list):
        raise PressjetError("the answer has no pages list")
    images: list[PageImage] = []
    for item in pages:
        if not isinstance(item, dict):
            raise PressjetError("a page image is not an object")
        data_url = item.get("dataUrl")
        if not isinstance(data_url, str) or not data_url.startswith(PNG_DATA_URL_PREFIX):
            raise PressjetError("a page image is not a data:image/png;base64, URL")
        images.append(
            PageImage(
                page_number=_int(item, "pageNumber"),
                width=_int(item, "width"),
                height=_int(item, "height"),
                png=_decode_base64(data_url[len(PNG_DATA_URL_PREFIX) :], "dataUrl"),
            )
        )
    return images


def _int(value: Mapping[str, Any], key: str) -> int:
    number = value.get(key)
    if isinstance(number, bool) or not isinstance(number, int):
        raise PressjetError(f"the answer's {key} is not an integer")
    return number


def _json(response: Response) -> Any:
    try:
        return response.json()
    except ValueError as error:
        raise PressjetError("the server answered with something that is not JSON") from error


def _decode_base64(data: str, key: str) -> bytes:
    try:
        return base64.b64decode(data, validate=True)
    except (binascii.Error, ValueError) as error:
        raise PressjetError(f"the answer's {key} is not valid base64") from error
