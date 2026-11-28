# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org).

## Unreleased

- Straight, solid top and bottom rules paint only the requested edges, removing faint outlines
  around signature lines.
- A view can set `keepTogether: true` to keep a section on one page when it fits and allow a
  longer section to paginate. Nested groups can move past preceding content on the same page.
- The Python signature example includes line, box and square fields and optional draft watermarks.

## 0.1.0-beta.1 · 2026-11-28

First public prerelease. [Install the binary and SDKs](docs/beta.md). The launch includes the benchmark explorer, six static guides, a local PDF SDK, reusable JSON templates and a static website with a WebAssembly PDF playground and optional on-device AI.

### Performance

- The optional HTML worker lays out repeated, single-line invoice rows in Rust and uses the print engine for complex HTML and page boundaries. The deployment can select the reference path with `PRESSJET_HTML_NATIVE_ROWS=0`.

### Changed

- Supported runtimes follow their projects' support windows. The SDKs now need Node 22, Python
  3.11, Go 1.26 and PHP 8.3 or newer; Node 18 and 20, Python 3.9 and 3.10, Go 1.22 to 1.25 and
  PHP 8.1 and 8.2 have reached or are about to reach their end of life. CI tests every supported
  version up to Node 26, Python 3.15, Go 1.27 and PHP 8.5.
- The crates use Rust edition 2024. Output is unchanged.
- Rust 1.100 builds the engine and the server (was 1.92). The server image runs on distroless
  Debian 13 and the HTML service on Python 3.15.
- Python SDK: `ErrorCode` and `DiagnosticCode` are `StrEnum`s, so `str(code)` is the code itself
  (`"invalid_document"`) rather than the member name.
- Go SDK: `Bool` and `Float` are marked `//go:fix inline`; Go 1.26's `new(true)` does the same.

- `lineHeight` given as a number or a percentage is now a multiple of the font size of the text
  it reaches and is inherited as a multiple, as in CSS. Before, it was turned into points with
  the `fontSize` written in the same style (18 when there was none) and inherited as points, so a
  `lineHeight: 1.3` on a page made a 22 pt heading overlap its own lines. Documents that set
  `lineHeight` without `fontSize` beside it, or inherit it into text of another size, change.

- Characters missing from the chosen face and from Liberation Sans are now drawn with an embedded
  DejaVu Sans (arrows, mathematical and technical symbols, check marks, box drawing) instead of an
  empty box. Documents without such characters render the same bytes as before.

- A publishable key may call `check` by default, beside `generate` and `preview`.

### Fixed

- The validator rejects properties defined for a different node type and blocks inside inline text.
  Earlier versions ignored those properties and omitted the blocks during painting.
- Documents with an explicit `fixed: false` now honor the same page breaks as an omitted flag.
- Documents using CSS color functions such as `color(srgb 1 0 0)` now paint the specified
  color. The older parser could ignore these declarations and paint the fallback color.
- Signed PDFs with multiple certificates use DER certificate-set ordering.

### Added

- Layout report: `POST /v1/check` and `pressjet check` say what is wrong with a document as data,
  each finding with its place as a JSON Pointer and a stated fix. It lists every unknown key at
  once with its replacement, characters without a glyph, nodes that reach past the page or their
  parent, words broken by a narrow column, a nearly empty last page, a heading left at the foot of
  a page and enlarged images. The format is [spec/check.schema.json](spec/check.schema.json).
- Command line: `pressjet render` prints the layout report after writing the PDF (`--quiet`
  turns it off), writes pages as PNG files with `--png`, `--scale` and `--pages`, and accepts an
  image `src` that names a PNG or JPEG file. A document that cannot be rendered is answered with
  everything wrong in it. `pressjet guide` prints the document format guide.
- SDKs: `check` in TypeScript, Python, Go and PHP returns the layout report as a typed value,
  with the diagnostic codes as constants (`DiagnosticCode`).
- Agent Skill `pressjet-pdf` for AI agents ([skills/](skills/README.md)), and a benchmark of
  agents making PDFs with and without it ([bench/agents](bench/agents/README.md)).

- Optional isolated HTML invoice endpoint and clients in all four SDKs. Print populated templates with attached images, repeated table headers, deployment fonts and PDF/UA-1 output.

- Engine: flexbox layout, windowed pagination, PDF writing, flow drawing, rasterization, merging and
  PAdES B-B signing, with four embedded font families.
- Server: API keys (single key or a key file reloaded on change), secret and publishable keys,
  per-key operations, origins and rate limits, CORS, RFC 9457 errors with JSON Pointer details,
  request ids, access log, Prometheus metrics, worker processes with memory caps and deadlines, a
  per-key result cache.
- Pagination: a block that would leave nothing of itself on a page stays there when nothing else
  flows on the page, instead of moving on forever behind a repeated header.
- Hardening: connection cap, header and body deadlines, and a per-key share of in-flight requests.
- Command line: `pressjet render`, `pressjet keys new`, `pressjet healthcheck`.
- Specification: JSON Schemas for documents and flows, OpenAPI 3.1, conformance fixtures.
- SDKs: TypeScript (with JSX), Go, PHP and Python.
