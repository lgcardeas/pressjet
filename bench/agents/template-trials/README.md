# Live model authoring trials

A Node application needs one dispatch slip per record, with a 32-point margin, one label at 14 points and a fixed document title. Four workflows ask the same model to deliver that result. Two design a reusable layout, one selects an existing layout and one emits the whole document. The literal labels are synthetic opaque identifiers.

| Workflow | What the model sees | What the model emits |
| --- | --- | --- |
| Native JSON | Design requirements and all records | Canonical JSON tree |
| New template | Design requirements and a compact grammar | Template with a loop and field binding |
| SDK builder | Design requirements and the three builder signatures | Reusable JavaScript function |
| Registered layout | Design requirements and descriptions of two existing layouts | One catalog ID |

The application provides real values to the template, builder and registered layout after the model finishes. Their prompts are identical across page counts. The catalog comparison assumes the desired layout was already designed, reviewed and installed. When the caller already knows its ID, the model call can be skipped entirely.

## Results

Medians over two fresh Claude Sonnet 5.5 sessions per cell. Each response completed in one turn with low effort. Input includes cache writes and reads. The 200-page native arm included one run with 4,591 cached input tokens. All other runs had zero cache reads. The time column is the elapsed model CLI process including network and startup.

| Workflow | Pages | Total input | Fresh input | Output | Model seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native JSON | 1 | 776.5 | 776.5 | 112 | 3.68 |
| New template | 1 | 788 | 788 | 83 | 3.96 |
| SDK builder | 1 | 753 | 753 | 75 | 4.89 |
| Registered layout | 1 | 766.5 | 766.5 | 9 | 3.46 |
| Native JSON | 200 | 4,910.5 | 2,615 | 15,787 | 69.32 |
| New template | 200 | 790 | 790 | 83 | 4.53 |
| SDK builder | 200 | 753 | 753 | 69 | 4.33 |
| Registered layout | 200 | 765 | 765 | 9 | 3.18 |

All 16 model responses rendered on the **first attempt**. For each result, the expanded tree matched an independent reference, the PDF matched the reference bytes, and Poppler extracted every expected label in order on its own physical page. These samples cover a single layout. The two independent sessions per cell cannot establish a population error rate or a general latency guarantee.

At 200 pages, authoring a reusable template saved 83.9% of total input and 99.47% of output versus emitting the entire JSON tree. A reusable SDK function was also efficient and used fewer input and output tokens than designing the new template. Against this stronger baseline, selecting a pre-existing design reduced median output from 69 to 9 tokens. Inspect [per-run verification](results/verified.csv), [exact replies and provider counters](results/observations.jsonl.gz), and [full prompts](trials.py).

For a separate measure of application prompt size, encoding just the user message using `o200k_base` gives 143 and 2,503 tokens for native JSON at 1 and 200 pages, 152 at both sizes for new templates, 122 for SDK code and 128 for the catalog. This OpenAI tokenizer measures the messages developers control. The Claude columns above are the actual provider counters with CLI overhead. [tiktoken](https://github.com/openai/tiktoken) · [Anthropic cache accounting](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)

## Writing original text

A separate test asks the model to write new English prose for four intake sections. Each independent batch contains two sections’ source facts and instructions for two sentences of 20–45 words. The application knows the headings and uses its registered section-report template. The comparison arm emits the two native section fragments in the same batches. Both arms write the actual paragraphs. Each resulting report fits on one page.

| Medians per four-section report | Native section fragments | Paragraph strings |
| --- | ---: | ---: |
| Cumulative model input | 1,724.5 | 1,505 |
| Cumulative model output | 1,822 | 257.5 |
| Output less reported thinking tokens | 649.5 | 257.5 |
| Sum of model call times, seconds | 17.95 | 8.09 |
| Reports passing all checks first time | 1 of 2 | 2 of 2 |

One native response chose an unsupported `section` node for two sections. The body-only workflow supplied the required IDs, counts, locations, heading order and paragraph lengths in both trials. The 85.9% reduction in reported output includes a difference in model reasoning. Counting output less thinking gives a 60.4% reduction. The time column sums the two measured CLI calls per report, independently of their scheduling.

The checks verify required facts. They do not establish that every new claim is supported. Responses in **both** arms describe receipts as being logged or recorded although the input only establishes arrival. These four reports cannot establish factuality or long-form coherence across 200 pages. [Prose prompts and checks](prose.py) · [Report measurements](results/prose-verified.csv) · [Exact responses](results/prose.jsonl.gz)

## Reproduction

Build the native Pressjet binary and the Node SDK from the repository root. The verifier uses Poppler's `pdftotext`, a local Docker daemon and the Node image to evaluate the SDK builder program inside a disposable container. Both the SDK code and the verifier mount read-only. The container has no network and its own process and memory limits. The model calls themselves have no tools and run in empty, temporary directories.

```sh
scripts/build-binary.sh
(cd sdks/typescript && pnpm install --frozen-lockfile && pnpm build)
docker pull node:24-bookworm-slim
python3 bench/agents/template-trials/verify.py bench/agents/template-trials/results
python3 bench/agents/template-trials/prose.py bench/agents/template-trials/results
```

To collect new samples, use a fresh output folder. These commands use an authenticated Claude Code CLI. Offline verification uses only the previously saved answers.

```sh
python3 bench/agents/template-trials/trials.py --out /tmp/pressjet-new-authorship-trials
python3 bench/agents/template-trials/verify.py /tmp/pressjet-new-authorship-trials
python3 bench/agents/template-trials/prose.py /tmp/pressjet-new-authorship-trials --generate
```

The reported run used Claude Code 2.1.310, an explicit model and system prompt, disabled tools and fresh sessions. Three independent design trials could run concurrently. The four catalog calls were run as a separate batch with two workers. The prose test balances the order of its two arms and uses two workers. Fresh sessions can share a provider prompt cache. [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference)
