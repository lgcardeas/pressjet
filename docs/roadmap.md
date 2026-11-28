# Roadmap

Ordered by what unlocks the most users. Each item keeps the guarantees Pressjet has today:
deterministic output, closed validation, no network access while rendering.

## Available for HTML invoices

The optional HTML endpoint supports print templates, repeated table headers, deployment-installed brand fonts and tagged PDF/UA-1 output. See [deployment and validation](self-hosting.md#print-existing-html-invoices).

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
