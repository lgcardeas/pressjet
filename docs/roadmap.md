# Roadmap

Ordered by what unlocks the most users. Each item keeps the guarantees Pressjet has today:
deterministic output, closed validation, no network access while rendering.

## Available for HTML invoices

The optional HTML endpoint supports print templates, repeated table headers, deployment-installed brand fonts and tagged PDF/UA-1 output. See [deployment and validation](self-hosting.md#print-existing-html-invoices).

## Available for AI agents

`pressjet render` and `pressjet check` report what is wrong with a document's layout as data, each
problem with its place and its fix; the same report is at `POST /v1/check`. An
[Agent Skill](../skills/README.md) teaches the format, and a [benchmark](../bench/agents/README.md)
measures agents making PDFs with and without it. See [agents/README.md](agents/README.md).

## Next for AI agents

The full plan, with the decisions behind it, is [agents/plan.md](agents/plan.md).

- **The binary on npm, PyPI and GitHub Releases**, so an agent's sandbox can install it.
- **MCP inside the binary** (`pressjet mcp` and `POST /mcp`), with one tool per operation and
  results returned as links, never as base64.
- **Templates with data**: a document designed once and rendered with a small data object, so a
  repeated document costs no layout tokens. Loops over rows belong here, so an agent does not need
  a script to build a long table.
- **An open specification** of the document format and the layout report, with a second
  implementation and conformance fixtures for every diagnostic.

## Next

- **Custom fonts for native JSON.** Register fonts per request (`fonts: [{ family, weight, style, src }]`) or per
  server (a fonts directory), with subsetting and caching by digest. The most requested feature for
  branded documents.
- **Links and outlines.** `link` nodes (URLs and internal anchors) and PDF bookmarks from headings.
- **SVG and vector graphics.** An `svg` node for logos, charts and barcodes without rasterizing.
- **react-pdf adapter.** `pressjet/react-pdf`: render an existing `@react-pdf/renderer` element tree
  through Pressjet, so teams can switch without rewriting templates.
- **Engine on crates.io** and as a **WebAssembly** build, to render in the browser or at the edge
  without a server.

## Maintenance

- **Text shaping on harfrust.** rustybuzz is unmaintained (RUSTSEC-2026-0206, not a
  vulnerability). Move shaping to its successor, harfrust, together with Krilla, and drop the
  advisory exception in `deny.toml`.

## Later

- **Native JSON tables** as a first-class node with header rows that repeat on every page.
- **Right-to-left text and complex scripts** (Arabic, Hebrew, Indic) with bidi and shaping.
- **Emoji and color fonts.**
- **PDF/A-2b** output for archiving, and **PDF/UA** tagging for native JSON documents.
- **Long-term signatures** (PAdES B-T and B-LT with timestamping and revocation data) and signing
  with keys held in a KMS or HSM.
- **Templates stored on the server**, rendered with data by id.
- **More SDKs:** Java/Kotlin, C#/.NET, Ruby, Rust client.

## Hosted Pressjet

A managed service built on the same server: accounts and API keys in a dashboard, usage metering
and billing, global regions, and higher limits.
