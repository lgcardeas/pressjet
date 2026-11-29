## Native HTML in Pressjet Beta 2

Render print HTML locally with `pressjet render invoice.html -o invoice.pdf` or send it to
`POST /v1/html`. The native engine supports print CSS, repeating table headers, PDF/A-2b and
PDF/UA-1. The optional WeasyPrint worker is available for reference renders.

- **Linux x86-64 and ARM64.** Download the executable or install it from the native Node package
  or Python platform wheel. Each installation includes the same CLI and HTTP server.
- **Native JSON tables.** The `table` node repeats the header across pages and keeps rows together.
- **Agent diagnostics.** Get document layout issues from the CLI or API. The TypeScript SDK ships
  reusable data-bound templates and the `pressjet-template` command.
- **Self-hosting.** Versioned images for the API and optional HTML worker are available on GHCR.

[Installation guide](https://github.com/tonysantana1492/pressjet/blob/v0.1.0-beta.2/docs/beta.md)
