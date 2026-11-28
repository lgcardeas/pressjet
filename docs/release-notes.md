## First public beta

Pressjet renders structured JSON locally or through a self-hosted HTTP service. The optional HTML worker prints populated markup with print CSS, embedded images and an accessible PDF profile. The service can also check layout, produce PNG previews, merge documents and apply PAdES B-B signatures.

- **Linux binaries** for x86-64 and ARM64. Each archive includes the CLI, server and notices. Verify the matching SHA-256 file before extracting.
- **Four SDKs** for TypeScript/JavaScript, Python, Go and PHP. The Node SDK includes a local renderer interface, deterministic data-bound templates and three starter layouts. Both native Node platform packages are attached.
- **Container images** for the API and isolated HTML worker, tagged by version on GHCR for linux/amd64 and linux/arm64. The matching Docker archives can also be loaded directly from this release with `docker load -i`.
- **Interactive benchmark explorer and blog.** Compare median and p95 HTTP time, CPU, memory, container size and PDF size against Gotenberg, Browserless, react-pdf and WeasyPrint. The launch study measured a 17-page invoice at 39.91 ms for native JSON and 236.93 ms for HTML.

[Install Beta 1](https://tonysantana1492.github.io/pressjet/beta.html) · [Benchmark explorer](https://tonysantana1492.github.io/pressjet/#benchmarks) · [Full installation guide](https://github.com/tonysantana1492/pressjet/blob/v0.1.0-beta.1/docs/beta.md)
