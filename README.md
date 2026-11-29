# Pressjet

**Beta 1** · [Get the binary and SDKs](docs/beta.md) · [Interactive benchmarks](https://tonysantana1492.github.io/pressjet/#benchmarks) · [Product site and playground](https://tonysantana1492.github.io/pressjet/) · [Blog](https://tonysantana1492.github.io/pressjet/blog/) · [Sitemap](https://tonysantana1492.github.io/pressjet/sitemap.xml)

**PDF generation that keeps up.** Describe a document as pages, boxes, text and images, styled
with flexbox; Pressjet lays it out, paginates it and writes the PDF in milliseconds. Run it
yourself as one small container, and call it from any language.

**17 pages in 39.91 ms.** On a 500-item invoice, Pressjet served native JSON in 89.8–98.2% less time than Gotenberg, Browserless, react-pdf and WeasyPrint. Pressjet served the HTML version in 236.93 ms. These are median HTTP times from 21 warm sequential requests per configuration on one logical CPU. [Compare timings, CPU and memory](https://tonysantana1492.github.io/pressjet/#benchmarks) · [Method and data](#benchmarks)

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

Add `"verification": { "id": "KY-2026-0001", "url": "https://verify.example.com/check" }` to a document and every page carries a QR, PDF417 or Data Matrix code in its margin with the document id, a digest of the source, the page number and an Ed25519 signature. `/v1/verify` reads a scanned code back and says whether it matches the source. Barcodes are also a node of their own. [Barcodes and verification codes](docs/verification.md)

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

**Codex used 47.2% fewer output tokens and took 38.7% less time with Pressjet on four PDF
tasks.** All 12 Codex exports in each condition passed the independent PDF checks.

On 28 November 2026 we ran **72 complete agent sessions** with the same model, task files, prompt
and installed PDF libraries within each agent. The default configuration let the agent choose its
own tools. The Pressjet configuration also supplied the project skill, the native renderer and the
template CLI. The primary prompt asked for a finished, checked PDF and left the method to the
agent. A follow-up added **12 sessions** with an explicit instruction to use an installed layout.
[Full benchmark report](reports/pdf-agent-benchmark.md) · [Study design and artifacts](bench/agents/results/2026-11-28-matched/README.md)

**Four general tasks.** Each agent produced a 140-line invoice, a report with a table, a technical
data sheet and a contract three times in each condition. Values are means per assigned export,
including attempts whose PDF failed a check. Total input includes cache reads. Fresh input excludes
those reads and includes cache writes. Time is wall clock for the entire CLI session. USD is
Claude Code’s reported estimate. Codex did not report a price.

| Agent | Available workflow | PDFs passing all checks | Total input | Fresh input | Output | Time | USD per attempt |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Code | Default | 12/12 | 114,023 | 11,735 | 2,340 | 20.2 s | $0.0806 |
| Claude Code | Pressjet available | 11/12 | 145,706 | 14,901 | 2,202 | 19.0 s | $0.0947 |
| Codex | Default | 12/12 | 214,821 | 18,042 | 2,441 | 57.3 s | — |
| Codex | Pressjet available | 12/12 | 158,904 | 18,701 | 1,288 | 35.1 s | — |

Output savings ranged from **44.4% to 50.1% for Codex** in a descriptive 95% bootstrap interval,
resampling the three pairs within each fixed task. Claude Code averaged 5.9% less output, with
a wider interval spanning an 11.1% increase to a 20.8% reduction.
[Per-task results and intervals](bench/agents/results/2026-11-28-matched/tables.md)

Codex consumed 26.0% less total input with Pressjet while its fresh input rose 3.7%.
Claude Code's total input rose 27.8% and its estimated cost per attempt rose 17.5%. One
Pressjet report wrapped a column heading across two lines and missed the single-line check.
The baseline PDFs identify their producers as ReportLab (all 12 Codex exports and 10 Claude
exports) or WeasyPrint (two Claude exports). All 24 general-task treatment PDFs identify Pressjet.
[Scored outputs and producer metadata](bench/agents/results/2026-11-28-matched/runs.csv)

**One versus 200 dispatch slips.** These tasks fit an existing Pressjet layout. Each cell below shows
mean **total input / output tokens** from three complete agent sessions. In the guided follow-up
the application supplied the exact template command after earlier sessions had revealed how agents
used the available tools. The default column reuses the original observations.

| Agent | Pages | Default | Pressjet available | Installed template named |
| --- | ---: | ---: | ---: | ---: |
| Claude Code | 1 | 91,218 / 850 | 83,900 / 723 | 73,245 / 362 |
| Claude Code | 200 | 92,287 / 906 | 84,424 / 725 | 80,981 / 613 |
| Codex | 1 | 97,092 / 837 | 96,461 / 392 | 88,774 / 532 |
| Codex | 200 | 126,810 / 875 | 126,107 / 652 | 108,248 / 622 |

Agents invoked the template CLI in **0/12** unprompted dispatch exports and **12/12**
guided exports. At 200 pages, supplying the command reduced full-session output by **32.3% for
Claude Code and 28.9% for Codex** relative to their default workflows. All 12 guided PDFs passed.
The application already had the design, so the guided figures exclude initial template authoring.
[Guided costs, times and PDFs](bench/agents/results/2026-11-28-guided/tables.md)

An earlier authoring test measured 99.47% fewer output tokens when the alternative was asking
the model to emit the full JSON document. In the end-to-end sessions above, the default agents
could write a short program to iterate over the records locally. [Template authoring and scaling report](reports/pdf-generation-tokens.md) · [Exact prompts and results](bench/agents/template-trials/README.md)

![Input and output tokens for every primary benchmark session, grouped by agent and task](bench/agents/results/2026-11-28-matched/tokens-by-task.png)

Each dot is one session, including its tool calls and checks. These measurements use Claude Code
2.1.310 with Sonnet 5.5 and Codex CLI 0.164.0 with GPT-6.1 Terra on this host. The default arm
includes the PDF tooling installed here. Poppler checked selectable content, pagination and
selected geometry. Visual design quality and some typography requirements need separate review.
[Per-run CSV](bench/agents/results/2026-11-28-matched/runs.csv) · [Offline verification and reproduction](bench/agents/results/2026-11-28-matched/README.md) · [Earlier single-repetition study](bench/agents/results/2026-11-28/README.md)

## Benchmarks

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
