# Roadmap

Pressjet keeps deterministic output, closed validation and no network access while rendering.

## Available

- **Print HTML.** In `main`, the native engine compiles print HTML and CSS to PDF, including PDF/A-2b
  and PDF/UA-1. The optional WeasyPrint service remains a reference renderer.
  [Deployment and validation](self-hosting.md#print-existing-html)
- **Native JSON tables.** The `table` node supports repeating header rows and keeps each row
  together across page breaks. [Document format](document-format.md#nodes)
- **Local agent tools.** `pressjet render`, `pressjet check`, `POST /v1/check`, an Agent Skill and
  reproducible benchmarks support the authoring and validation loop.
  [Agent guide](agents/README.md)
- **Local templates with data.** The TypeScript SDK and `pressjet-template` support bounded
  expansion and repetition. [Template guide](agents/templates.md)
- **Distribution and benchmarks.** GitHub Releases carries Linux x86-64 and ARM64 binaries and
  all four SDKs. The browser playground renders with WebAssembly, and the invoice benchmark
  includes Dompdf and jsPDF. [Install the beta](beta.md) · [Invoice benchmark](../bench/competitors/README.md)

## Next release

- **Ship the native HTML engine in the public beta.** Verify local CLI rendering and the HTTP API
  with the same invoice.
- **Publish to npm and PyPI.** Verify a clean registry install and local HTML rendering on Linux
  x86-64 and ARM64.

## Next for AI agents

- **Templates in the native CLI.** Render and check an authored template with a data object.
- **MCP inside the binary.** Add `pressjet mcp` over stdio and `POST /mcp` over HTTP with diagnostics
  and file paths or resource links.
- **Conformance for the open specification.** The document and layout-report schemas are public.
  Add fixtures for every diagnostic, a second implementation and structured-output schema profiles.

[Agent plan](agents/plan.md)

## Next for the engine

- **Links on images and in PDF/UA.** Extend the existing text links to those outputs.
- **Floats and inline images.** Extend the limited HTML float support to text wrapping, and paint
  images inside a line of native text.
- **SVG and vector graphics.** Add an `svg` node for logos and charts.
- **Text shaping on harfrust.** Move from rustybuzz together with Krilla and remove the
  RUSTSEC-2026-0206 advisory exception.
- **react-pdf adapter.** Render an existing `@react-pdf/renderer` element tree through Pressjet.
- **Engine distribution.** Publish the engine to crates.io and package the WebAssembly build for
  browser and edge integrations.

## Later

- **BookStack and CiviCRM benchmark.** Compare Pressjet and Dompdf on the manual and letter batch
  with matching HTML, assets, fonts and limits. Measure latency, valid output throughput, CPU and
  memory, and verify content, pagination, recipient separation and links.
- **Right-to-left text and complex scripts.** Support Arabic, Hebrew and Indic text with
  bidirectional layout and shaping.
- **Emoji and color fonts.**
- **Long-term signatures.** Add PAdES B-T and B-LT with timestamping and revocation data, and
  signing with keys held in a KMS or HSM.
- **Server-stored templates.** Render with data by template ID or content digest.
- **More SDKs.** Java/Kotlin, C#/.NET, Ruby and a Rust client.

## Hosted Pressjet

A managed service with accounts and API keys, usage metering and billing, regional deployments,
and remote MCP with OAuth and agent-scoped budgets.
