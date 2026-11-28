# Tokens and local render time

This benchmark measures the text an application would send and receive under specific authoring protocols. It runs the production SDK and native renderer. The companion [agent benchmark](../README.md) measures actual model sessions, including tools, errors and retries.

## Reproduce

From the repository root, build the native Linux executable and the SDK, then install the tokenizer in an isolated Python environment. Node 22+, Python 3.10+, the Poppler `pdftotext` utility and a working Pressjet executable are required. The first tokenizer run downloads the two vocabularies; subsequent runs use the local cache.

```sh
scripts/build-binary.sh
(cd sdks/typescript && pnpm install --frozen-lockfile && pnpm build)
python3 -m venv /tmp/pressjet-tokens
/tmp/pressjet-tokens/bin/pip install -r bench/agents/tokens/requirements.txt
/tmp/pressjet-tokens/bin/python bench/agents/tokens/measure.py --output /tmp/pressjet-results
```

`PRESSJET_BINARY` can point to an existing compatible build. Use `--pages 1 10 --trials 6` for a shorter run. The recorded run used `taskset -c 5` to pin the entire process tree to one Linux CPU. Results include the binary hash, runtime versions, raw observations and PDF hashes. [Environment](results/environment.json) · [Measurements](results/)

## Workloads and protocols

- **Ledger.** The app holds 12 rows per dispatch with three printed cells per row. Each dispatch occupies its own page. A literal author needs every record. A layout designer can work with the field contract and one toy row, while the app retains the complete dataset. A builder function operating on the same application data measures the existing code-based alternative.
- **Prose.** Each page has a title and four distinct synthetic paragraphs of about 50 words each. Each prompt contains per-page topic cues. The replies contain the entire prose. The fixed text generator gives all arms identical content and length. This synthetic workload measures the payload for authoring those words and makes no claim about their creative quality.
- **Archived outputs.** Four real documents authored in the existing Codex benchmark are re-encoded from minified native JSON to inline tuples and rendered twice. The counts describe saved layouts. Those agents originally wrote generator scripts, so the file counts alone cannot reconstruct their session usage. [Archived results](results/historical.csv)

The exact task briefs, data contracts, language instructions, examples and prescribed responses are in [workloads.mjs](workloads.mjs). Every JSON answer is minified, including the baseline. The input column counts all prompt text; the output column counts the complete expected answer. The metric excludes provider framing, hidden instructions, reasoning, tool calls, retry traffic and cache discounts. Counts use the original tiktoken implementation for both `o200k_base` and `cl100k_base`. [Tokenizer](https://github.com/openai/tiktoken) · [Token counts](results/tokens.csv)

| Protocol | Model receives | Expected model output |
| --- | --- | --- |
| Native inline | Task, minimal native guide, all necessary source records or topics | Full canonical tree |
| Compact inline | Same source and task, tuple guide | All nodes and text in tuples |
| Bound external | Task, tuple and binding rules, contract, toy row | Reusable template |
| Builder external | Task, builder guide, same contract and toy row | Reusable JS builder function |
| Bound read all | Bound external prompt plus every source record | Same reusable template |
| Bound and content | Topics, tuple, binding and data instructions | One template plus the newly authored data |
| Content only | Topics and output contract for a template held by the app | All newly authored data |
| Content only, batched | Up to four topics per independent request, same task and contract each time | Four pages of authored data per reply at most |

For the batched arm the program reassembles the independent replies in order and checks the complete expanded tree. Keeping the history of all preceding batches would add input traffic that this protocol avoids. A previously validated, app-selected layout with existing application data needs zero fresh model requests.

## Measured token counts

Each pair below gives **input / output** tokens in `o200k_base`. The ledger template and builder see the sample and contract at all sizes. They do not read the recorded data. When source inspection is required the 200-page ledger template uses **54,273 / 138**. The input saving depends on data already available to the application.

| Pages | Ledger, native | Ledger, bound external | Prose, native | Prose, four-page batches |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 459 / 1,213 | 294 / 138 | 194 / 378 | 133 / 268 |
| 10 | 2,888 / 12,021 | 294 / 138 | 380 / 3,657 | 543 / 2,639 |
| 50 | 13,682 / 60,055 | 294 / 138 | 1,224 / 18,233 | 2,507 / 13,185 |
| 100 | 27,176 / 120,099 | 294 / 138 | 2,319 / 36,629 | 4,946 / 26,541 |
| 200 | 54,161 / 240,184 | 294 / 138 | 4,523 / 73,341 | 9,950 / 53,178 |

At 200 ledger pages, the template saves 99.46% of input tokens and 99.94% of output tokens relative to emitting the native tree. The existing JS builder also has a constant payload and uses 214 / 184 tokens. On these particular prompts it has the lowest combined count. Choosing the JSON template gives a declarative interface with field binding, bounded expansion and reusable validation.

For 200 authored prose pages, a single content-only reply uses 4,462 / 52,933. Its output saves 27.83%. The four-page protocol uses 50 calls, a maximum reply of 1,072 tokens and 18.93% fewer combined tokens than the single native tree. The single native reply would exceed some models' output limits. The unbatched figures quantify the full artifact. New content has to be produced once, so total payload grows with content length. Fixed page density in these workloads makes that growth approximately linear in pages.

## Render time and fidelity

Each workload runs at 1, 10, 50, 100 and 200 **physical** pages. The SDK builders independently produce the reference tree. The program checks deep equality after expansion, then checks the complete PDF bytes against the reference on every timed run. Poppler extracts every page and the program compares its full whitespace-normalized text against every expected heading, cell or paragraph in order. Historical PDFs receive the tree and byte checks. These tests check equivalence to the renderer's output for a known layout; whether a model chooses the right layout is a separate experiment. [Hashes](results/pdfs.csv)

The timer starts before parsing the model reply and stops when `renderLocal` returns the PDF bytes. The bound ledger takes existing app records in memory; the bound prose arm also parses the model-authored data JSON. All arms use the same binary and start a fresh render process per sample. Each of the six possible arm orders occurs three times per size. A reference render and tree-equivalence checks warm up the workload. The comparison omits model inference, application I/O, hashing and Poppler extraction.

| 200 pages | Native median | Bound median | Median paired time change | Approx. 95% bootstrap interval |
| --- | ---: | ---: | ---: | ---: |
| Ledger | 274.80 ms | 274.10 ms | −0.27% | −2.94% to +1.35% |
| Prose | 198.27 ms | 210.90 ms | +1.44% | −4.80% to +5.62% |

Preparation alone took a median 1.84 ms for the bound ledger and 6.02 ms for the native ledger. Inline conversion took 15.48 ms and its median paired total penalty was 3.34%. The intervals allow a slowdown, especially on prose. The paired median summarizes per-round percentage differences and can differ from the ratio of the two arm medians. These runs on one host measure observed cost and cannot establish a universal latency guarantee. For each interval, 10,000 bootstrap resamples with replacement of the 18 same-round relative differences give the 2.5th and 97.5th percentiles of their medians. Measurements within a process can be correlated. [Medians and standard deviations](results/timing.csv) · [Paired intervals](results/paired.csv) · [Raw timings](results/samples.csv)
