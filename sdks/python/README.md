# Pressjet for Python

**Beta 1** · [Install this SDK from the versioned GitHub release](https://github.com/tonysantana1492/pressjet/blob/v0.1.0-beta.1/docs/beta.md#choose-an-sdk).

The official Python SDK for [Pressjet](https://github.com/tonysantana1492/pressjet), an open PDF
rendering service. Build a document tree with plain functions and render it to PDF, preview it as
images, draw flows, merge, rasterize and sign PDFs.

- Python 3.11+, fully typed (`py.typed`), no dependencies beyond the standard library.
- A synchronous `Client` and an `asyncio` `AsyncClient` with the same methods.
- Retries, timeouts and typed errors as described in the
  [SDK design](https://github.com/tonysantana1492/pressjet/blob/main/docs/sdk-design.md).

## Install

```sh
python -m pip install https://github.com/tonysantana1492/pressjet/releases/download/v0.1.0-beta.1/pressjet-0.1.0b1-py3-none-any.whl
```

## Quick start

```python
import pressjet
from pressjet import document, page, text

invoice = document(
    page(
        text("Invoice INV-001", style={"fontSize": 20, "fontWeight": "bold"}),
        text("Billed to ", text("Acme Corp.", style={"fontWeight": "bold"})),
        size="A4",
        style={"padding": 40, "fontFamily": "Helvetica"},
    ),
    title="Invoice INV-001",
)

with pressjet.Client(api_key="pj_sk_...", base_url="http://localhost:8080") as client:
    pdf = client.generate(invoice)

with open("invoice.pdf", "wb") as file:
    file.write(pdf)
```

`examples/invoice.py` is a complete example.

The [signature example](examples/signatures.py) builds a section you can append to a contract.
Choose `line` (default), `box` or `square` ([PDF sample](examples/signature-styles.pdf)).
To mix appearances, pass individual
`signature_field(name, appearance)` values to `signature_section`. With the matching CLI on
your path, this command generates a two-signer sheet with the optional diagonal draft stamp.

```sh
python examples/signatures.py --style box --watermark diagonal "Ana López" "Priya Shah" | pressjet render - -o signatures.pdf
```

## Builders

```python
from pressjet import document, page, view, text, image, page_number
```

| Builder | Children | Keyword properties |
| --- | --- | --- |
| `document(*pages, title=None, author=None)` | pages | |
| `page(*children, size=None, style=None)` | views, text, images | `size`: `"LETTER"`, `"A4"`, `"LEGAL"`, `"A5"` |
| `view(*children, style=None, fixed=None, wrap=None, break_=None, keep_together=None)` | views, text, images | |
| `text(*children, style=None, fixed=None, wrap=None, break_=None)` | strings, numbers, text, images | |
| `image(src, style=None, fixed=None, wrap=None, break_=None)` | none | `src`: bytes, base64 or a `data:` URL |
| `page_number(template="{pageNumber} / {totalPages}", style=None, fixed=True)` | none | |

- Positional arguments are children; properties are keyword-only.
- `fixed=True` repeats a node on every page (headers, footers), `wrap=False` keeps it on one page
  and `break_=True` starts it on a new page. The trailing underscore avoids the `break` keyword;
  the node holds the schema's `"break"` key.
- `None` and `False` children are dropped and nested lists or tuples are flattened, so
  conditional content and comprehensions read naturally:

  ```python
  view(
      [text(line.name) for line in lines],
      is_paid and text("PAID", style={"color": "#16a34a"}),
  )
  ```

- Numbers inside text become strings (`2.0` becomes `"2"`).
- Properties left unset are omitted, never sent as `null`.
- Image bytes are encoded as standard padded base64; a string `src` is passed through unchanged.
- Nodes are plain `dict`s (typed as `TypedDict`s such as `DocumentNode`) that `json.dumps`
  serializes to [`spec/document.schema.json`](https://github.com/tonysantana1492/pressjet/blob/main/spec/document.schema.json).
- `Style` is a `TypedDict` with every style property of the schema, using its camelCase keys and
  `Literal` types for the allowed values, so editors and type checkers complete and check them.

## Client

| Method | Returns |
| --- | --- |
| `generate(document)` | PDF `bytes` |
| `preview(document, options=None)` | `Preview(pdf, total_pages, pages)` |
| `check(document)` | `Check(ok, page_count, pages, diagnostics, dropped)`, the layout report |
| `draw(flow, append_pdfs=None)` | PDF `bytes` |
| `merge(pdfs)` | PDF `bytes` |
| `rasterize(data, options=None)` | `Raster(total_pages, pages)` |
| `sign(pdf, *, name, reason, signing_time)` | PDF `bytes` |
| `info()` | the server's capabilities as a `dict` |
| `health()` | `{"status": "ok", "version": ...}` |

`check` reports what is wrong with a document without rendering it, each problem with a JSON
Pointer and a fix ([the codes](https://github.com/tonysantana1492/pressjet/blob/main/docs/layout-report.md)).
A document that cannot be rendered is a report with `ok` false, not an exception, so it may be any
JSON value, such as one a model wrote:

```python
report = client.check(json.loads(model_output))
for problem in report.errors:
    print(problem.code, problem.pointer, problem.fix)
if any(problem.code == DiagnosticCode.MISSING_GLYPH for problem in report.diagnostics):
    ...
```

- `pages` is a list of `PageImage(page_number, width, height, png)`, where `png` holds the decoded
  PNG bytes.
- `options` is a `RasterOptions` dict: `scale`, `maximumPages`, `maximumInputPixels`, `mimeType`,
  `maximumImageDimension`. To rasterize an image instead of a PDF, set `mimeType`.
- Binary inputs (`pdfs`, `append_pdfs`, `data`, `pdf`) accept `bytes`, `bytearray` or
  `memoryview`, which the SDK encodes as base64, or a string that is already base64 or a `data:`
  URL.
- `flow` is a flow as plain JSON data ([`spec/flow.schema.json`](https://github.com/tonysantana1492/pressjet/blob/main/spec/flow.schema.json)).
- `signing_time` must be a timezone-aware `datetime`; it is sent as RFC 3339 in UTC. A naive
  `datetime` raises `ValueError` rather than guessing its time zone. Use
  `datetime.now(timezone.utc)`.
- Every method also takes keyword-only `timeout` (seconds) and `headers` that apply to that call.

## Async

`AsyncClient` has the same options and methods, as coroutines:

```python
import asyncio
import pressjet


async def main() -> None:
    async with pressjet.AsyncClient() as client:
        pdf = await client.generate(invoice)


asyncio.run(main())
```

It runs the standard-library HTTP transport in a worker thread with `asyncio.to_thread`, so calls
never block the event loop and the package keeps zero dependencies. Cancelling a call stops
waiting at once; the worker thread finishes the HTTP exchange in the background, bounded by the
timeout.

## Errors

All errors derive from `pressjet.PressjetError`.

| Error | When |
| --- | --- |
| `APIError` | The server refused the request. Has `status`, `code`, `title`, `detail`, `request_id` and `retry_after` (seconds or `None`). |
| `PressjetConnectionError` | The server could not be reached or the connection failed. `__cause__` keeps the underlying error. |
| `PressjetTimeoutError` | The call, including retries, did not finish within the timeout. A subclass of `PressjetConnectionError`. |
| `ResponseTooLargeError` | The answer was larger than `max_response_bytes`. |

`APIError`'s message reads `"<title>: <detail> (<code>, request <request_id>)"`. `ErrorCode` is a
`str` enum of every code in [`spec/openapi.yaml`](https://github.com/tonysantana1492/pressjet/blob/main/spec/openapi.yaml); an answer that is not a
problem document gets the code `http_<status>`.

```python
from pressjet import APIError, ErrorCode

try:
    client.generate(invoice)
except APIError as error:
    if error.code == ErrorCode.INVALID_DOCUMENT:
        print("Fix the document:", error.detail)  # names a JSON Pointer such as /children/0
    else:
        raise
```

## Configuration

```python
pressjet.Client(
    api_key=None,  # else PRESSJET_API_KEY; sent as Authorization: Bearer <key>
    base_url=None,  # else PRESSJET_URL, else http://localhost:8080
    timeout=60.0,  # seconds for the whole call, including retries
    max_retries=2,  # after 429, 502, 503, 504 and connection failures
    max_response_bytes=128 * 2**20,  # larger answers raise ResponseTooLargeError
    headers=None,  # extra headers on every request
)
```

Options are keyword-only. Rendering is a pure function of the request, so every operation is
safe to retry. Retries wait for `Retry-After` when the server sends it, otherwise
`0.5 s × 2^attempt` with ±25% jitter, capped at 8 s, and never past the timeout: when the wait
would end after the deadline, the last error is raised at once. The timeout bounds each socket
operation and is checked between reads of the answer. Every request sends
`User-Agent: pressjet-python/<version>` and a fresh `X-Request-Id`, one per attempt (pass your own
in `headers` to trace a call). Requests go through `urllib.request`, so the standard proxy
environment variables apply.

`Client` holds no open connections; `close()` and the context manager exist so code can manage it
like other clients.

## Development

```sh
docker run --rm -v "$PWD/../..:/repo" -w /repo/sdks/python python:3.13-slim \
  sh -c "pip install -q -e '.[dev]' && pytest -q && mypy --strict src tests examples && ruff check ."
```

Integration tests run against a real server when `PRESSJET_TEST_URL` and `PRESSJET_TEST_API_KEY`
are set (`scripts/test-server.sh` starts one), and are skipped otherwise.

## License

Apache-2.0.

## HTML invoices

With HTML enabled on the server, `client.html("<p>Invoice 42</p>")` returns PDF bytes. Pass print stylesheets, image attachments and the optional PDF/UA-1 profile in the HTML settings. [Deployment and limits](../../docs/self-hosting.md#print-existing-html-invoices)
