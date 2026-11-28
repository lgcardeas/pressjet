# Leases: Pressjet against Chromium, page for page

PitaRent, a property manager, measured Pressjet 0.1.0-beta.1 on its lease documents on
November 28, 2026 and found that its HTML was refused, that the native JSON took 23 pages where
Chromium took 19, and that PDF/A and PDF/UA were missing. This folder holds its synthetic lease set
(made-up names and addresses, given by PitaRent as a public fixture) and the check that now runs
in CI.

| File | What it is |
| --- | --- |
| [content.py](content.py) | The five documents: a 2-page notice, a 4-page addendum and leases of 16, 40 and 104 clauses. |
| [build.py](build.py) | Writes each in every form: PitaRent's original print HTML and CSS, unchanged (`.html`); PitaRent's port to the 0.1 native format (`.port.json`); the native format with its own rules (`.json`); the same asking for PDF/A-2b and PDF/UA-1 (`.standards.json`). |
| [reference/](reference) | Gotenberg 8.39 (Chromium 156) rendering the original HTML with Archivo installed. |
| [compare.py](compare.py) | Compares a PDF with the reference, with poppler only. |
| [check.py](check.py) | Renders everything with a Pressjet binary, compares, and validates the standards version with veraPDF. |

```bash
python3 bench/leases/check.py target/release/pressjet --table \
  --verapdf verapdf/cli@sha256:3252b49319482369382ab44bcc661d5f7ac6f14d0d5d84a62df2d89b936c28c0
```

## Results

"Page starts" counts the pages that begin with the same three words as Chromium's page of that
number. Text is compared word for word with whitespace, list markers, footers, repeated table
headers and hidden signature markers left out. "Signature places" are PitaRent's hidden
`[[sig:…]]` markers (HTML and port) or named nodes (`id`, native JSON) found in the PDF.

| Lease | Source | Pages (Chromium) | Same text | Page starts | Footers | Stranded headings | Signature places |
| --- | --- | --- | --- | --- | --- | --- | --- |
| notice | original HTML | 2 (2) | yes | 2/2 | 2/2 | 0 | 1 |
| notice | native JSON | 2 (2) | yes | 2/2 | 2/2 | 0 | 1 |
| notice | 0.1 port | 2 (2) | yes | 2/2 | 2/2 | 0 | 1 |
| addendum | original HTML | 4 (4) | yes | 4/4 | 4/4 | 0 | 3 |
| addendum | native JSON | 4 (4) | yes | 4/4 | 4/4 | 0 | 3 |
| addendum | 0.1 port | 4 (4) | yes | 2/4 | 4/4 | 0 | 3 |
| lease10 | original HTML | 9 (9) | yes | 9/9 | 9/9 | 0 | 8 |
| lease10 | native JSON | 9 (9) | yes | 9/9 | 9/9 | 0 | 8 |
| lease10 | 0.1 port | 10 (9) | yes | 2/9 | 10/10 | 0 | 8 |
| lease20 | original HTML | 19 (19) | yes | 19/19 | 19/19 | 0 | 8 |
| lease20 | native JSON | 19 (19) | yes | 19/19 | 19/19 | 0 | 8 |
| lease20 | 0.1 port | 20 (19) | yes | 2/19 | 20/20 | 0 | 8 |
| lease50 | original HTML | 45 (45) | yes | 45/45 | 45/45 | 0 | 8 |
| lease50 | native JSON | 45 (45) | yes | 45/45 | 45/45 | 0 | 8 |
| lease50 | 0.1 port | 47 (45) | yes | 2/45 | 47/47 | 0 | 8 |

The original HTML and the native JSON match Chromium on every page of all five leases. The 0.1
port, which ties each heading to its whole first paragraph with `wrap: false` (the only tool 0.1
had), still takes extra pages; with `keepWithNext` on the headings the native version does not need
it.

The `.standards.json` version of every lease passes veraPDF 1.30.4's PDF/A-2b and PDF/UA-1
profiles, and still does after `/v1/sign`.

## Speed

Measured with `crates/pressjet-engine/examples/speed.rs` in one process, best of 27 runs pinned to
one core of an Intel Core i7-1265U shared with other work:

| Lease | Native JSON | With PDF/A-2b + PDF/UA-1 |
| --- | --- | --- |
| lease20 (19 pages) | 37.9 ms | 38.7 ms |
| lease50 (45 pages) | 90.7 ms | 93.2 ms |

The CLI compiles and renders the original HTML of lease20 in 56 ms, process start included.
PitaRent measured Gotenberg at 385 ms for the same lease on its machine.

## What is not compared

Alignment, column widths and spacing are not checked by numbers; look at the PDFs. Chromium's
table auto layout can give columns a few points more or less than Pressjet's.
