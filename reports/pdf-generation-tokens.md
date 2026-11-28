# How many tokens does an AI-generated PDF need?

For an app exporting existing records, the model can design the layout once and the app can supply the data on every export. In a live trial with 200 dispatch slips, asking Claude for a template used **83.9% fewer input tokens and 99.47% fewer output tokens** than asking it to write the entire native JSON document. The template took 83 output tokens at both one and 200 pages. Pressjet expanded it locally and produced the same PDF bytes. Once an app knows the layout and holds the records, subsequent exports need **zero model calls**. When the model writes new prose, the amount of text determines how output scales. [Live trials](../bench/agents/template-trials/README.md) · [Application integration](../docs/agents/templates.md)

## Designing or selecting the layout

Claude Sonnet 5.5 received a brief to print one label per A4 page. For the full JSON workflow, it received every record. For the template and SDK function, it received the data contract. For layout selection, it chose between two registered designs. Each method ran twice at each size. All 16 responses reproduced the reference tree and PDF bytes on the first attempt. An independent extractor checked the full text and its order on each physical page. [Per-session results](../bench/agents/template-trials/results/verified.csv)

| Model response | Input / output, 1 page | Input / output, 200 pages | Model CLI time, 200 pages |
| --- | ---: | ---: | ---: |
| Complete native JSON | 776.5 / 112 | 4,910.5 / 15,787 | 69.32 s |
| New JSON template | 788 / 83 | 790 / 83 | 4.53 s |
| SDK builder function | 753 / 75 | 753 / 69 | 4.33 s |
| Registered layout ID | 766.5 / 9 | 765 / 9 | 3.18 s |

Values are medians. Input includes CLI instructions, cache writes and cache reads. One full-JSON session read 4,591 cached tokens. Counting fresh input alone, the 200-page medians were 2,615 for the native document and 790 for the template. Time includes model and network latency. The SDK function took fewer tokens to design than the template. The declarative template lets an app validate and apply the design without executing model-authored code. [Measurements](../bench/agents/template-trials/results/verified.csv) · [Provider cache accounting](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)

## Who needs to read the data?

The SDK exposes `expandTemplate(template, data)`. An `each` instruction iterates through records in order, and `field` inserts a text value or binds an encoded image. The model can see the name of the logo field while its bytes stay inside the app. A missing field produces an error. The versioned authoring format expands locally into the native Pressjet JSON document. [Template schema](../spec/template.schema.json) · [Conformance tests](../sdks/typescript/test/template.test.ts)

In a ledger with twelve three-cell rows per page, a layout designed from a data sample took **294 input and 138 output tokens** at all five sizes from one to 200 pages. A full native document at 200 pages took 54,161 and 240,184 respectively. If the model had to inspect every record, the same template still took 138 output tokens, but input rose to **54,273**. Shortening the node syntax alone saved 22% of output on that ledger and 11–16.5% on four historical documents. These figures count prescribed messages and replies with `o200k_base`. The harness also counts them with `cl100k_base`. The table above uses actual provider-reported session counts. [Reproducible payloads](../bench/agents/tokens/README.md) · [Historical documents](../bench/agents/tokens/results/historical.csv)

## Original prose scales with the amount written

With a stored report template, the app can keep the headings and ask the model for paragraphs. Eight live calls produced four short reports. Requesting paragraphs alone reduced the median cumulative input from 1,724.5 to 1,505 tokens and output from 1,822 to 257.5. Total output fell 85.9%, including reasoning. After subtracting reported reasoning tokens, the reduction was **60.4%**. Both paragraph-only reports passed on the first attempt. One of the two reports written as nodes used an unknown node type. Both methods sometimes claimed a delivery had been logged when the source established only that it had arrived. Generated prose still needs factual checks. [Writing trial and scoring rules](../bench/agents/template-trials/prose.py) · [Per-report results](../bench/agents/template-trials/results/prose-verified.csv)

A separate scaling test used four synthetic paragraphs per page and independent requests of up to four pages. At **1, 10, 50, 100 and 200 pages**, total output was **268, 2,639, 13,185, 26,541 and 53,178 tokens**. At 200 pages the largest reply took 1,072 tokens. The 50 requests accumulated 9,950 input tokens because they repeated instructions. The app assembled each batch in order and verified the entire document tree. With bounded text density and context per batch, total payload grew linearly. Cross-document fact checking can require additional context. The 200-page test used prescribed text. The live writing trial covered four sections per report. [Counts by document size](../bench/agents/tokens/results/tokens.csv)

## Render time and fidelity

On a pinned CPU, the local benchmark rotated three methods and measured 18 runs per method, workload and size. Each measurement included tree preparation, process startup and rendering. Every run checked the PDF bytes. Poppler verified all text in order on every reference page, including 2,400 ledger rows and 800 synthetic paragraphs at 200 pages. A separate test compared binding an image from app data with supplying its bytes through the SDK builder. [Methods and environment](../bench/agents/tokens/README.md) · [PDF hashes](../bench/agents/tokens/results/pdfs.csv) · [Image test](../sdks/typescript/test/template.test.ts)

For the 200-page ledger, median render time was **274.80 ms for native JSON and 274.10 ms for a template**. For prose the medians were **198.27 and 210.90 ms**. Measured within each round, the median time change was −0.27% for the ledger (approximate 95% interval −2.94% to +1.35%) and +1.44% for prose (−4.80% to +5.62%). The paired percentages summarize within-round differences, which can differ from dividing the two overall medians. At one page the median times differed by less than 0.3 ms in both workloads. These observations describe one machine. [Medians and samples](../bench/agents/tokens/results/timing.csv) · [Paired differences](../bench/agents/tokens/results/paired.csv)

## Applying the results to Export PDF

An app can select a saved layout by ID for recurring exports. For a new layout, send the model the field names, types and design requirements, check its template against representative records, then save the validated version. For new prose, send the facts for each section, assemble replies by section ID and render once. This lets the app retry a failed section independently and retain the source records, PDFs and full diagnostics locally. The SDK includes starter layouts for dispatch slips, dispatch lists and section reports. [Integration guide](../docs/agents/templates.md) · [Model trials](../research_notes/pdf-generation-tokens/model-trials.md) · [Format notes](../research_notes/pdf-generation-tokens/formats.md) · [Measurement notes](../research_notes/pdf-generation-tokens/measurements.md)
