# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org).

## [Unreleased]

### Performance

- The optional HTML worker lays out repeated, single-line invoice rows in Rust and uses the print engine for complex HTML and page boundaries. The deployment can select the reference path with `PRESSJET_HTML_NATIVE_ROWS=0`.

### Fixed

- The validator rejects properties defined for a different node type and blocks inside inline text.
  Earlier versions ignored those properties and omitted the blocks during painting.
- Documents with an explicit `fixed: false` now honor the same page breaks as an omitted flag.
- Documents using CSS color functions such as `color(srgb 1 0 0)` now paint the specified
  color. The older parser could ignore these declarations and paint the fallback color.
- Signed PDFs with multiple certificates use DER certificate-set ordering.

### Added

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
