# Pressjet

**Beta 1** · [Get the binary and SDKs](docs/beta.md) · [Interactive benchmarks](https://tonysantana1492.github.io/pressjet/#benchmarks) · [Product site and playground](https://tonysantana1492.github.io/pressjet/) · [Blog](https://tonysantana1492.github.io/pressjet/blog/) · [Sitemap](https://tonysantana1492.github.io/pressjet/sitemap.xml)

**PDF generation that keeps up.** Describe a document as pages, boxes, text and images, styled
with flexbox; Pressjet lays it out, paginates it and writes the PDF in milliseconds. Run it
yourself as one small container, and call it from any language.

**17 pages in 39.91 ms.** On a 500-item invoice, Pressjet served native JSON in 89.8–98.2% less time than Gotenberg, Browserless, react-pdf and WeasyPrint. Pressjet served the HTML version in 236.93 ms. These are median HTTP times from 21 warm sequential requests per configuration on one logical CPU. [Compare timings, CPU and memory](https://tonysantana1492.github.io/pressjet/#benchmarks) · [Method and data](#benchmarks)

**A 47-page lease in 117.8 ms from the same HTML.** Gotenberg took 402.5 ms and peaked at 570 MiB;
Pressjet peaked at 37 MiB with the same pages, text and page starts. [Migration benchmark](#moving-documents-off-gotenberg)

**Agents spend less with Pressjet.** Claude Code used 38.7% fewer output tokens and 29.0% less
time, and Codex 52.8% and 45.0%, than with their own PDF code. [Agent study](#measured-pdf-exports-with-claude-code-and-codex)

**20 pages in 22.6 ms over HTTP.** The batch of itemized invoices took a median of 22.6 ms from Pressjet JSON and 288.9 ms from Gotenberg HTML. At 200 pages the medians were 226.6 ms and 1,064.5 ms. [Invoice downloads](https://tonysantana1492.github.io/pressjet/?pages=200#native-benchmark) · [Benchmark and raw data](bench/invoice-batch)

## Why Pressjet

- **Fast at every length.** About 2 ms of CPU per page, whether the document has 1 page or
  500. Pagination lays out only what decides the next page break, so long documents do not slow
  down quadratically.
- **Small and self-contained.** One Rust binary, fonts compiled in, no browser, no LibreOffice, no
  shell in the image. It starts in milliseconds and idles at under 20 MiB.
- **Bounded rendering.** The native engine validates JSON against a closed schema and reads no files during rendering. The optional HTML service runs without external network access and uses attached images and deployment-installed fonts. Both paths enforce admission, memory limits and deadlines.
- **A real API.** API keys, per-key rate limits, browser keys locked to your origins, error
  answers that say exactly what is wrong and where, Prometheus metrics, and key rotation without a
  restart.
- **Everything PDFs need.** Generate, preview as PNG, draw long flowing text, merge, rasterize and
  sign (PAdES).
- **Made for AI agents too.** `pressjet render` says what is wrong with the page as data, each
  problem with its place and its fix, so an agent corrects a document without looking at it.
  [What that costs, measured](#agents)
- **SDKs everywhere.** TypeScript (with JSX, no React needed), Go, PHP and Python, all built from
  one specification.

## Quick start

### Export a PDF from a Node.js app

```ts
import { writeFile } from "node:fs/promises";
import { document, page, text } from "pressjet";
import { renderLocal } from "pressjet/local";

const invoice = document({ title: "Invoice 42" }, page({}, text({}, "Invoice 42")));
await writeFile("invoice-42.pdf", await renderLocal(invoice));
```

The release package selects a native executable for Linux x64 or ARM64 when installed with its matching native package.
The app runs it on demand. For source builds and custom executable paths, see the
[local SDK instructions](sdks/typescript/README.md#export-a-pdf-locally-in-nodejs).

### Generate a PDF with an AI-authored layout

Give the model the field names and the design brief once. Bind application data to the saved
JSON template and pass the resulting native document to `renderLocal`. A known layout can
render any number of records without another model call. The SDK includes a template authoring
command and three starter designs. [Authoring guide](docs/agents/templates.md) ·
[Live model trials](bench/agents/template-trials/README.md) ·
[1–200 page measurements](bench/agents/tokens/README.md)

### Render over HTTP

Run the server:

```bash
export PRESSJET_API_KEY="$(openssl rand -hex 32)"
docker run -d --rm -p 127.0.0.1:8080:8080 -e PRESSJET_API_KEY ghcr.io/tonysantana1492/pressjet:0.1.0-beta.1
```

To build the image from a source checkout:
`docker build -t ghcr.io/tonysantana1492/pressjet:0.1.0-beta.1 .`

Render from TypeScript:

```bash
release=https://github.com/tonysantana1492/pressjet/releases/download/v0.1.0-beta.1
npm install "$release/pressjet-0.1.0-beta.1.tgz"
```

```ts
import { Pressjet, document, page, text, view } from "pressjet";

const pressjet = new Pressjet({ apiKey: process.env.PRESSJET_API_KEY });

const pdf = await pressjet.generate(
  document({ title: "Invoice 42" },
    page({ size: "A4", style: { padding: 40, fontSize: 11 } },
      view({ style: { flexDirection: "row", justifyContent: "space-between" } },
        text({ style: { fontSize: 22, fontWeight: "bold" } }, "Invoice"),
        text({}, "No. 42")),
      text({ style: { marginTop: 24 } }, "Thank you for your business."))));
```

Or with JSX, by setting `"jsxImportSource": "pressjet"` in `tsconfig.json`:

```tsx
import { Document, Page, Text } from "pressjet";

const invoice = (
  <Document title="Invoice 42">
    <Page size="A4" style={{ padding: 40 }}>
      <Text style={{ fontSize: 22, fontWeight: "bold" }}>Invoice</Text>
    </Page>
  </Document>
);
```

Or with plain HTTP:

```bash
curl -s http://localhost:8080/v1/generate \
  -H "authorization: Bearer $PRESSJET_API_KEY" -H "content-type: application/json" \
  -d '{"version":1,"layout":{"type":"document","properties":{},"children":[
        {"type":"page","properties":{"size":"A4"},"children":[
          {"type":"text","properties":{},"children":["Hello, PDF"]}]}]}}' > hello.pdf
```

### Print an existing HTML invoice

Call `await pressjet.html(populatedHtml)`: the HTML and its print CSS compile into the native format and render with the same engine, so leases and invoices print page for page as Chrome prints them ([lease benchmark](bench/leases/README.md)), with `@page` margin boxes, running headers, tables with repeated headers, `@font-face` and PDF/A-2b or PDF/UA-1 output. A WeasyPrint reference service can be added with `engine: "reference"`. [What the compiler reads](docs/html.md) · [Deployment](docs/self-hosting.md#print-existing-html)

### Show where a document came from

Add `"verification": { "id": "OH-2026-0417", "url": "https://verify.example.com/check" }` to a document and every page carries a QR, PDF417 or Data Matrix code in its margin with the document id, a digest of the source, the page number and an Ed25519 signature. `/v1/verify` reads a scanned code back and says whether it matches the source. Barcodes are also a node of their own. [Barcodes and verification codes](docs/verification.md)

## SDKs

| Language | Beta installation | Source |
| --- | --- | --- |
| TypeScript / JavaScript | SDK tarball and matching Linux renderer for local export | [TypeScript SDK](sdks/typescript) |
| Python | Universal wheel for Python 3.11+ | [Python SDK](sdks/python) |
| Go | `go get github.com/tonysantana1492/pressjet/sdks/go@v0.1.0-beta.1` | [Go SDK](sdks/go) |
| PHP | ZIP as a Composer path repository | [PHP SDK](sdks/php) |
| Other languages | HTTP + JSON | [OpenAPI](spec/openapi.yaml) |

[Copy the beta installation commands](docs/beta.md#choose-an-sdk).

Every SDK builds the same [conformance document](spec/fixtures/invoice.document.json) in its tests,
so a document means the same thing in every language. How SDKs behave is fixed in
[docs/sdk-design.md](docs/sdk-design.md).

## The document format

A document is a tree of five node kinds:

| Node | Holds | Like |
| --- | --- | --- |
| `document` | pages; `title`, `author` | the file |
| `page` | blocks; `size` (`LETTER`, `A4`, `LEGAL`, `A5`) | a page template that flows onto as many pages as it needs |
| `view` | blocks | a `div` with `display: flex` |
| `text` | strings, nested `text` spans, images | a paragraph |
| `image` | PNG or JPEG as base64 | an `img` |

Styles are a flexbox subset of CSS in camelCase (`flexDirection`, `justifyContent`, `padding`,
`borderRadius`, `fontWeight`…) with points, `mm`, `cm`, `in`, `%`, `vw` and `vh`. `fixed` repeats a
node on every page (headers and footers), `wrap: false` keeps a block on one page, `break` starts a
new page, and `pageNumberText` prints "Page 3 of 12". The full guide is
[docs/document-format.md](docs/document-format.md); the machine-readable schema is
[spec/document.schema.json](spec/document.schema.json).

If you know [react-pdf](https://react-pdf.org), you already know the format: the node kinds and
style names are the same.

## Self-hosting

One image, configured with environment variables:

```bash
docker run -d -p 8080:8080 \
  -e PRESSJET_API_KEYS_FILE=/keys/keys.json -v $PWD/keys:/keys:ro \
  ghcr.io/tonysantana1492/pressjet:0.1.0-beta.1
```

```bash
docker run --rm ghcr.io/tonysantana1492/pressjet:0.1.0-beta.1 keys new --id my-backend
```

prints a new key and the line to add to the key file. The file is re-read when it changes, so keys
rotate without a restart. Secret keys (`pj_sk_`) are for servers; publishable keys (`pj_pk_`) work
only from the browser origins they list. Everything is in [docs/self-hosting.md](docs/self-hosting.md),
including rate limits, signing certificates, metrics, scaling and the security model. A Compose
file and a Kubernetes manifest are in [deploy/](deploy).

## Agents

An AI agent that can run a command can make a PDF with Pressjet. It writes the document as JSON,
runs one command and reads a report:

```text
$ pressjet render doc.json -o out.pdf
out.pdf: 4 pages, 1 error
error missing_glyph at /children/0/children/2 (page 4): 1 character(s) have no glyph in the embedded fonts and print as empty boxes: U+4E2D
  fix: Replace them with characters the fonts cover (Latin, Greek, Cyrillic, punctuation, currency, arrows, mathematical and technical symbols), or draw them as an image.
```

The report covers what a model cannot see without rendering and looking: characters with no
glyph, content past the page edge or larger than its box, overlapping lines, words broken by a
narrow column, a nearly empty last page, a heading left at the foot of a page, and every unknown
key at once with its replacement. It is specified in [docs/layout-report.md](docs/layout-report.md)
and served at `POST /v1/check`. The [Agent Skill](skills/README.md) teaches an agent the format;
`pressjet guide` prints the same guide. More in [docs/agents](docs/agents/README.md).

### Measured PDF exports with Claude Code and Codex

**With Pressjet, Claude Code used 38.7% fewer output tokens, 11.7% less total input and 29.0%
less time; Codex used 52.8% fewer output tokens, 37.5% less total input and 45.0% less time.**
Every PDF made with Pressjet passed the independent checks.

On 29 November 2026 each agent produced the same four documents (a 140-line invoice, a report
with a table and a running header, a technical data sheet and a contract) five times with its own
tools and five times with Pressjet available. The prompt never mentions Pressjet; in the Pressjet
condition the agent finds the [Agent Skill](skills/README.md) and the `pressjet` binary and decides
for itself. Codex ran with a home that held only its login, so no skill installed on the machine
reached either condition. Values are means per assigned export. Total input includes cache reads;
fresh input excludes them. Time is wall clock for the whole CLI session. USD is Claude Code's own
estimate; Codex reports none.

| Agent | Workflow | PDFs passing | Total input | Fresh input | Output | Time |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Claude Code | Default | 20/20 | 120,178 | 12,268 | 2,441 | 19.9 s |
| Claude Code | Pressjet | 20/20 | 106,155 | 6,595 | 1,497 | 14.1 s |
| Codex | Default | 19/20 | 139,288 | 9,996 | 2,178 | 51.9 s |
| Codex | Pressjet | 20/20 | 86,998 | 10,428 | 1,028 | 28.5 s |

Every task improved for both agents. In the interleaved run, where both conditions alternated,
Claude Code's estimated cost fell 11.1%; the Pressjet sessions above were rerun as a separate batch
after a fix, with a warm prompt cache, so their fresh input and cost are not compared here.
[Study, per-task results and caveats](bench/agents/results/2026-11-29-phase2/README.md) ·
[Per-run CSV](bench/agents/results/2026-11-29-phase2/runs.csv)

What made the difference, found in the session transcripts of an earlier study:

- **A short skill.** The skill is about 1,000 tokens and points to `pressjet guide <topic>` for the
  rest. A loaded skill is read again on every turn, so its size is paid many times.
- **One command that also checks.** `pressjet render build.py -o out.pdf` runs the agent's script,
  renders the JSON it prints and lists the first and last line of each page as the PDF's text
  reads. The agent needs no pdftotext, page images or verifier of its own.
- **A `table` node and `hideOnFirstPage`.** A table with a repeating header is one node with
  columns and rows, and a running header from page 2 on is one property, so the agent writes less
  and guesses nothing.

The earlier study, on 28 November, found the opposite for Claude Code (27.8% more input) and
overstated Codex's input savings: its default arm read a ReportLab skill installed on the
benchmark machine. [That study](bench/agents/results/2026-11-28-matched/README.md) ·
[Intermediate study with the short skill only](bench/agents/results/2026-11-29-clean/README.md)

When an application already has a reviewed layout, the template CLI renders it with no layout
work by the model: naming the installed template cut 200-page dispatch output by 32.3% for Claude
Code and 28.9% for Codex. [Guided-session results](bench/agents/results/2026-11-28-guided/tables.md) ·
[Template authoring and scaling](reports/pdf-generation-tokens.md)

These measurements use Claude Code 2.1.310 with Sonnet 5.5 and Codex CLI 0.164.0 with GPT-6.1
Terra on one host. Five repetitions of four documents is limited evidence for other documents,
models or machines. Poppler checked selectable content, pagination and selected geometry; visual
design needs separate review.

## Benchmarks

### Moving documents off Gotenberg

Five lease documents were printed from the same HTML and CSS by Gotenberg 8.39 (Chromium 156) and
by Pressjet, and from native JSON by Pressjet. Each cell shows the median HTTP time, CPU time and
sampled peak memory of seven warm requests. Both services had one pinned logical CPU and 1 GiB.
Every Pressjet PDF had Chromium's page count, and the lease check confirms the same text and page
starts on every page.

| Document | Pages | Gotenberg HTML | Pressjet HTML | Pressjet JSON |
| --- | ---: | ---: | ---: | ---: |
| Notice | 2 | 230.6 ms · 227.7 ms CPU · 533.4 MiB | 6.2 ms · 5.6 ms CPU · 25.0 MiB | 4.6 ms · 4.0 ms CPU · 24.5 MiB |
| Addendum | 4 | 254.9 ms · 252.2 ms CPU · 538.3 MiB | 16.8 ms · 11.3 ms CPU · 25.8 MiB | 10.5 ms · 8.7 ms CPU · 25.5 MiB |
| Lease, 16 clauses | 10 | 272.2 ms · 270.5 ms CPU · 542.5 MiB | 31.8 ms · 29.8 ms CPU · 27.9 MiB | 20.4 ms · 20.0 ms CPU · 27.0 MiB |
| Lease, 40 clauses | 20 | 275.7 ms · 275.1 ms CPU · 550.8 MiB | 51.2 ms · 50.1 ms CPU · 30.6 MiB | 37.0 ms · 36.4 ms CPU · 29.2 MiB |
| Lease, 104 clauses | 47 | 402.5 ms · 402.1 ms CPU · 570.0 MiB | 117.8 ms · 116.4 ms CPU · 37.4 MiB | 95.4 ms · 92.1 ms CPU · 35.2 MiB |

On the 47-page lease, moving the same HTML to Pressjet cut HTTP time by **70.7%**, CPU time by
**71.1%** and peak memory by **93.4%** (570 MiB to 37 MiB). Native JSON was faster still. Measured
on 29 November 2026. [Method and page-for-page check](bench/leases/README.md) ·
[Individual requests](bench/leases/results/resources.csv) ·
[Move one invoice off Gotenberg](https://tonysantana1492.github.io/pressjet/blog/migrate-one-invoice.html)

### Native JSON, HTML row layout and competing renderers

Each renderer produced a **17-page invoice with 500 line items**. The table shows median HTTP latency, CPU time and sampled peak memory from 21 warm, sequential requests, plus the observed p95 latency. All engines shared one logical CPU and each deployment had a 1 GiB budget. Pressjet HTML measurements include the API and its isolated worker.

| Renderer | Median (ms) | p95 (ms) | CPU (ms) | Peak RAM (MiB) |
| --- | ---: | ---: | ---: | ---: |
| Pressjet JSON | 39.91 | 65.12 | 38.34 | 18.80 |
| Pressjet HTML | 236.93 | 349.09 | 233.40 | 81.81 |
| Gotenberg | 390.32 | 540.57 | 388.95 | 280.92 |
| Browserless | 690.88 | 885.59 | 681.10 | 658.44 |
| Pressjet HTML (reference) | 2,022.92 | 2,689.90 | 1,998.05 | 117.45 |
| react-pdf | 2,113.62 | 3,371.15 | 2,037.53 | 129.96 |
| WeasyPrint | 2,231.05 | 2,643.47 | 2,161.69 | 84.45 |

On this Flexbox invoice the Rust row layout reduced median Pressjet HTML latency by **88.3%**. The two HTML configurations received identical source and produced **byte-identical PDFs in all 66 paired requests** across the three sizes, including warm-ups. Poppler checked every invoice item, amount, total and page footer across all seven paths.

The native JSON endpoint uses Pressjet’s document tree. The HTML endpoint automatically selects the row engine when it can verify the CSS and text geometry. Tables, PDF/UA and branded documents keep their full print path.

![Median HTTP latency, CPU time, CPU utilization and peak RAM for seven rendering paths at 1, 100 and 500 invoice items](bench/results/native-html-rows.png)

[Raw measurements](bench/results/native-html-rows.csv) · [Medians and p95](bench/results/native-html-rows-summary.csv) · [Reproduce this run](bench/competitors/README.md#measure-the-rust-html-row-engine) · [Earlier six-way comparison](bench/competitors/README.md#compare-native-json-and-public-html-with-the-other-renderers)

### Earlier five-renderer run

Five renderers generated the same synthetic invoices with 1, 100 and 500 line items. The table shows the **500-item invoice (17 pages)** from the instrumented run on November 27, 2026. Each container had 1 CPU and 1 GiB of RAM. Timing started after warm-up, with one client and seven sequential requests per renderer and size.

All values are medians per invoice. Peak RAM is the highest container memory sample recorded during each request.

| Renderer | HTTP latency (ms) | CPU time (ms) | Peak RAM (MiB) | PDF size (KiB) |
| --- | ---: | ---: | ---: | ---: |
| Pressjet 0.1.0 | 84.56 | 83.97 | 15.79 | 97.31 |
| Gotenberg 9.10.3 | 519.59 | 540.11 | 265.55 | 53.13 |
| Browserless Chromium 2.64.4 | 1,043.35 | 1,055.29 | 461.82 | 375.24 |
| WeasyPrint 70.0 | 2,328.03 | 2,323.04 | 81.66 | 50.73 |
| react-pdf 4.9.2 | 3,016.95 | 3,057.55 | 124.76 | 48.69 |

Pressjet had the lowest latency and CPU time on this workload. react-pdf produced the smallest PDF. Pressjet rendered its native JSON tree, react-pdf used React components, and the other three engines rendered HTML. Font embedding and tagging defaults varied. RAM includes the service and its child processes, sampled every 5 ms, so short peaks can be missed.

![Latency, CPU and sampled peak container memory for all five renderers at three invoice sizes](bench/results/invoice-resources.png)

[Per-request measurements](bench/results/invoice-resources-2026-11-27.csv) · [Summary CSV](bench/results/invoice-resource-summary.csv) · [Method, page previews and reproduction steps](bench/competitors/README.md)

### Identical HTML input

The [local HTML importer](experiments/html-invoices/COMMON.md) computes print layout with WeasyPrint and writes the PDF with Pressjet. The [four-engine comparison](experiments/html-invoices/COMMON.md#reproduce-the-identical-html-benchmark) sends identical HTML to each service and times the full request through the benchmark adapters. These measurements predate the public HTML endpoint. For an 18-item invoice with one warm client, median HTTP times were **48.85 ms** for Pressjet, **154.94 ms** for WeasyPrint, **422.43 ms** for Gotenberg and **906.05 ms** for Browserless.

### Public HTML endpoint and native JSON

On a 500-item freight invoice the production API took **4.01 s from HTML** and **51.59 ms from native JSON** (median of seven warm requests per format, cache disabled). Both outputs contained all 500 items and the correct total. The HTML worker computes print layout before native PDF writing. Use these endpoint measurements when sizing the HTML deployment.

![HTTP latency, combined CPU time and separate container memory for 1, 100 and 500 invoice items](bench/results/html-production.png)

[Per-request measurements](bench/results/html-production.csv) · [Hardware, quotas and reproduction](docs/self-hosting.md#measure-html-and-native-invoices)


### Page scaling and concurrent clients with Gotenberg 8

Measured on 2026-11-27 with [bench/bench.py](bench/bench.py), which anyone can rerun. Each engine ran
in a container limited to 1 CPU and 1 GiB on the same machine. The document is a synthetic invoice
(header, charge rows, totals, a page-number footer) sized to each page count; Gotenberg received the
same invoice as HTML, which is how Chromium-based services are used. Every request was a different
document, so no cache answered, and Pressjet ran with one worker.

| Pages | Pressjet | Gotenberg 8 (Chromium) | Pressjet CPU per page |
| --- | --- | --- | --- |
| 1 | 2.6 ms | 410 ms | 2.4 ms |
| 6 | 11 ms | 405 ms | 1.8 ms |
| 50 | 94 ms | 714 ms | 1.9 ms |
| 100 | 218 ms | 1.19 s | 2.1 ms |
| 200 | 493 ms | 2.67 s | 2.4 ms |
| 500 | 1.08 s | not run | 2.2 ms |

With 8 concurrent clients and one CPU each, Pressjet rendered 544 one-page documents per second
(p95 22 ms) and Gotenberg 1.6 (p95 7.5 s).

## Project layout

```text
crates/pressjet-engine   the engine: layout, pagination, PDF writing, raster, merge, sign
crates/pressjet-server   the `pressjet` binary: HTTP server, worker pool, keys, CLI
spec/                    JSON Schemas, OpenAPI, conformance fixtures
sdks/                    typescript, go, php, python
docs/                    guides and design notes
deploy/                  Compose and Kubernetes examples
bench/                   benchmark scripts
```

## License

Pressjet is [fair source](https://fair.io): the engine and server are under the
[Functional Source License 1.1](LICENSE.md) (FSL-1.1-ALv2), and the SDKs and specification are under
[Apache 2.0](LICENSES/Apache-2.0.txt).

In short: use, modify and self-host Pressjet for any purpose, commercial included, except offering it
to others as a competing PDF rendering product or service. Each release becomes Apache 2.0 two years
after it is published. [docs/licensing.md](docs/licensing.md) explains what is and is not allowed.

## Contributing

Issues and pull requests are welcome; read [CONTRIBUTING.md](CONTRIBUTING.md) first. Report security
issues privately as described in [SECURITY.md](SECURITY.md).
