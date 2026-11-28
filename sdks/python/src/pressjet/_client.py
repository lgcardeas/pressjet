"""The synchronous and asynchronous Pressjet clients."""

import asyncio
import base64
import binascii
import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from types import TracebackType
from typing import Any, Callable, Generic, Literal, Optional, TypedDict, TypeVar, Union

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

Document = Union[DocumentNode, Mapping[str, Any]]
"""A document tree built with the builders, or the same shape as plain JSON data."""
Flow = Mapping[str, Any]
"""A flow (``spec/flow.schema.json``) as plain JSON data."""
Binary = Union[BinaryData, str]
"""Bytes (encoded as base64 by the SDK), or a string that is already base64 or a ``data:`` URL."""
Options = Union[RasterOptions, Mapping[str, Any]]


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


@dataclass(frozen=True)
class _Call(Generic[T]):
    method: str
    path: str
    body: Optional[Mapping[str, Any]]
    parse: Callable[[Response], T]


class _Operations:
    """Builds each operation's request and parses its answer; shared by both clients."""

    def __init__(
        self,
        api_key: Optional[str],
        base_url: Optional[str],
        timeout: float,
        max_retries: int,
        max_response_bytes: int,
        headers: Optional[Mapping[str, str]],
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
    def html(html: str, settings: Optional[HtmlOptions]) -> _Call[bytes]:
        body: dict[str, Any] = dict(settings or {})
        if settings is not None and "images" in settings:
            body["images"] = {
                url: encode_binary(value) for url, value in settings["images"].items()
            }
        body.update(version=API_VERSION, html=html)
        return _Call("POST", "/v1/html", body, _bytes)

    @staticmethod
    def preview(document: Document, options: Optional[Options]) -> _Call[Preview]:
        body = {"version": API_VERSION, "layout": document, "options": dict(options or {})}
        return _Call("POST", "/v1/preview", body, _preview)

    @staticmethod
    def draw(flow: Flow, append_pdfs: Optional[Sequence[Binary]]) -> _Call[bytes]:
        body: dict[str, Any] = {"version": API_VERSION, "flow": flow}
        if append_pdfs is not None:
            body["appendPdfs"] = [encode_binary(pdf) for pdf in append_pdfs]
        return _Call("POST", "/v1/draw", body, _bytes)

    @staticmethod
    def merge(pdfs: Sequence[Binary]) -> _Call[bytes]:
        body = {"version": API_VERSION, "pdfs": [encode_binary(pdf) for pdf in pdfs]}
        return _Call("POST", "/v1/merge", body, _bytes)

    @staticmethod
    def rasterize(data: Binary, options: Optional[Options]) -> _Call[Raster]:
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
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        max_response_bytes: int = DEFAULT_MAX_RESPONSE_BYTES,
        headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        self._operations = _Operations(
            api_key, base_url, timeout, max_retries, max_response_bytes, headers
        )

    @property
    def base_url(self) -> str:
        return self._operations.transport.settings.base_url

    def _run(
        self, call: _Call[T], timeout: Optional[float], headers: Optional[Mapping[str, str]]
    ) -> T:
        response = self._operations.transport.send(
            call.method, call.path, call.body, timeout=timeout, headers=headers
        )
        return call.parse(response)

    def generate(
        self,
        document: Document,
        *,
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> bytes:
        """Renders a document to PDF and returns its bytes."""
        return self._run(_Operations.generate(document), timeout, headers)

    def html(
        self,
        html: str,
        settings: Optional[HtmlOptions] = None,
        *,
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> bytes:
        """Prints populated HTML using the server's optional layout service."""
        return self._run(_Operations.html(html, settings), timeout, headers)

    def preview(
        self,
        document: Document,
        options: Optional[Options] = None,
        *,
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> Preview:
        """Renders a document and returns the PDF with one PNG per page."""
        return self._run(_Operations.preview(document, options), timeout, headers)

    def draw(
        self,
        flow: Flow,
        append_pdfs: Optional[Sequence[Binary]] = None,
        *,
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> bytes:
        """Draws a flow on fixed pages, optionally followed by the pages of other PDFs."""
        return self._run(_Operations.draw(flow, append_pdfs), timeout, headers)

    def merge(
        self,
        pdfs: Sequence[Binary],
        *,
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> bytes:
        """Joins PDFs into one, in order."""
        return self._run(_Operations.merge(pdfs), timeout, headers)

    def rasterize(
        self,
        data: Binary,
        options: Optional[Options] = None,
        *,
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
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
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> bytes:
        """Signs a PDF with the server's certificate (PAdES B-B).

        ``signing_time`` must be timezone-aware; it is sent as RFC 3339 in UTC. A naive
        ``datetime`` raises ``ValueError`` because its moment is ambiguous.
        """
        return self._run(_Operations.sign(pdf, name, reason, signing_time), timeout, headers)

    def info(
        self,
        *,
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> dict[str, Any]:
        """What the server offers and its limits."""
        return self._run(_Operations.info(), timeout, headers)

    def health(
        self,
        *,
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> dict[str, Any]:
        """Liveness: ``{"status": "ok", "version": ...}``."""
        return self._run(_Operations.health(), timeout, headers)

    def close(self) -> None:
        """Releases resources. Each request uses its own connection, so this holds nothing."""

    def __enter__(self: S) -> S:
        return self

    def __exit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc: Optional[BaseException],
        traceback: Optional[TracebackType],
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
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        max_response_bytes: int = DEFAULT_MAX_RESPONSE_BYTES,
        headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        self._operations = _Operations(
            api_key, base_url, timeout, max_retries, max_response_bytes, headers
        )

    @property
    def base_url(self) -> str:
        return self._operations.transport.settings.base_url

    async def _run(
        self, call: _Call[T], timeout: Optional[float], headers: Optional[Mapping[str, str]]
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
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> bytes:
        """Renders a document to PDF and returns its bytes."""
        return await self._run(_Operations.generate(document), timeout, headers)

    async def html(
        self,
        html: str,
        settings: Optional[HtmlOptions] = None,
        *,
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> bytes:
        """Prints populated HTML using the server's optional layout service."""
        return await self._run(_Operations.html(html, settings), timeout, headers)

    async def preview(
        self,
        document: Document,
        options: Optional[Options] = None,
        *,
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> Preview:
        """Renders a document and returns the PDF with one PNG per page."""
        return await self._run(_Operations.preview(document, options), timeout, headers)

    async def draw(
        self,
        flow: Flow,
        append_pdfs: Optional[Sequence[Binary]] = None,
        *,
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> bytes:
        """Draws a flow on fixed pages, optionally followed by the pages of other PDFs."""
        return await self._run(_Operations.draw(flow, append_pdfs), timeout, headers)

    async def merge(
        self,
        pdfs: Sequence[Binary],
        *,
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> bytes:
        """Joins PDFs into one, in order."""
        return await self._run(_Operations.merge(pdfs), timeout, headers)

    async def rasterize(
        self,
        data: Binary,
        options: Optional[Options] = None,
        *,
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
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
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> bytes:
        """Signs a PDF with the server's certificate; ``signing_time`` must be timezone-aware."""
        return await self._run(_Operations.sign(pdf, name, reason, signing_time), timeout, headers)

    async def info(
        self,
        *,
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> dict[str, Any]:
        """What the server offers and its limits."""
        return await self._run(_Operations.info(), timeout, headers)

    async def health(
        self,
        *,
        timeout: Optional[float] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> dict[str, Any]:
        """Liveness: ``{"status": "ok", "version": ...}``."""
        return await self._run(_Operations.health(), timeout, headers)

    async def aclose(self) -> None:
        """Releases resources. Each request uses its own connection, so this holds nothing."""

    async def __aenter__(self: A) -> A:
        return self

    async def __aexit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc: Optional[BaseException],
        traceback: Optional[TracebackType],
    ) -> None:
        await self.aclose()


def rfc3339(moment: datetime) -> str:
    """RFC 3339 in UTC, for example ``2026-01-02T03:04:05Z``. Naive datetimes are refused."""
    if moment.tzinfo is None or moment.tzinfo.utcoffset(moment) is None:
        raise ValueError(
            "signing_time must be timezone-aware, for example datetime.now(timezone.utc)"
        )
    utc = moment.astimezone(timezone.utc)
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
