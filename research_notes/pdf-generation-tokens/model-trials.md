# Live authoring trials with Claude Sonnet

## Tokens used by each representation

When exporting 200 pages of existing records, writing a new template reduced median total input by 83.9% and median output by 99.47% relative to writing the full native JSON tree. Selecting a registered layout took nine output tokens at both sizes. Each cell contains two independent, single-turn sessions. Total input includes uncached input, cache creation and cache reads. Elapsed time covers the model CLI and network. [Per-session results](../../bench/agents/template-trials/results/verified.csv) · [Provider accounting](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)

| Response | Pages | Median total input | Median fresh input | Median output | Median CLI seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full native JSON | 1 | 776.5 | 776.5 | 112 | 3.68 |
| New declarative template | 1 | 788 | 788 | 83 | 3.96 |
| JavaScript builder function | 1 | 753 | 753 | 75 | 4.89 |
| Registered layout ID | 1 | 766.5 | 766.5 | 9 | 3.46 |
| Full native JSON | 200 | 4,910.5 | 2,615 | 15,787 | 69.32 |
| New declarative template | 200 | 790 | 790 | 83 | 4.53 |
| JavaScript builder function | 200 | 753 | 753 | 69 | 4.33 |
| Registered layout ID | 200 | 765 | 765 | 9 | 3.18 |

One 200-page full-JSON session read 4,591 cached tokens. The others recorded zero cache reads. Cache creation can carry its own price. This experiment measures tokens and time. Counting the user message alone with OpenAI's `o200k_base` gives 143 / 2,503 tokens for native JSON at one / 200 pages, 152 / 152 for the template, 122 / 122 for JavaScript and 128 / 128 for the catalog. These counts illustrate prompt size using a different tokenizer from Claude's. [Prompts](../../bench/agents/template-trials/trials.py) · [tiktoken](https://github.com/openai/tiktoken)

The builder and template both let the renderer read application records locally. The builder took fewer tokens even for the initial design. A known layout ID permits future exports without a model call. Asking a model to select the ID can serve a natural-language interface. At one page native JSON required less input and less time than designing a template. This was a small study with one model, one simple label layout and two catalog choices, one of which implemented the exact brief. [Trial results](../../bench/agents/template-trials/results/verified.csv)

## Generating original prose

Eight further sessions produced four one-page reports, two per method. Each report covered four sections in two independent batches. Each batch received its own synthetic facts and a request for two sentences of 20–45 words. One method returned native section fragments. The other returned paragraphs for the app's section-report template. [Protocol and checks](../../bench/agents/template-trials/prose.py) · [Results](../../bench/agents/template-trials/results/prose-verified.csv)

| Median per complete report | Native fragments | Paragraphs only |
| --- | ---: | ---: |
| Cumulative input | 1,724.5 | 1,505 |
| Cumulative provider output | 1,822 | 257.5 |
| Output after subtracting reported reasoning | 649.5 | 257.5 |
| Sum of call times in seconds | 17.95 | 8.09 |
| Reports passing on the first attempt | 1 of 2 | 2 of 2 |

Provider output fell 85.9%. Subtracting reported reasoning, which was higher in native replies, gives a 60.4% reduction. A native batch invented the node type `section`. Both paragraph-only reports passed full-document extraction, required-fact, order and length checks. Both methods sometimes claimed deliveries had been logged where the facts established only arrival. New prose needs a separate assessment of factual support. [Exact replies and usage](../../bench/agents/template-trials/results/prose.jsonl.gz) · [Verification](../../bench/agents/template-trials/results/prose-verified.csv)

## Fidelity and protocol

All 16 label responses matched an independently built native tree on the first attempt and produced identical reference PDF bytes at their size. Poppler verified the text in order on every physical page. The task specified one opaque label per A4 page, an exact title and styles. The comparator checked the complete structure, fonts and geometry encoded in the properties. Both 200-page native replies retained all 200 labels in one turn. Only the native condition received the full records. The other conditions used the schema and the app supplied records afterward. The real SDK expanded the templates. JavaScript replies ran with the real builders inside disposable containers with read-only mounts, no secrets and no network. [Harness](../../bench/agents/template-trials/trials.py) · [Verifier](../../bench/agents/template-trials/verify.py)

Each response came from a fresh Claude Code 2.1.310 session using `claude-sonnet-5-5`, low effort, an explicit short system prompt, disabled tools and no persistence. Verification ran afterward with no model calls. Full JSON and both authoring conditions received the same brief and a short guide for their format. The template and program prompts omitted the record count. The catalog prompt described two layouts and its four sessions ran after the authoring conditions. The archive records exact responses, input, output, cache counters, elapsed time and verification. Provider latency includes network conditions, and the internal CLI prompt breakdown is unavailable. [Trial runner](../../bench/agents/template-trials/trials.py) · [CLI reference](https://code.claude.com/docs/en/cli-reference)

The earlier multi-turn agent benchmark already allowed scripts that build the tree. For a developer already using reusable code, the JavaScript condition is the relevant authoring comparison. The fidelity result covers these labels. The writing trial covered four sections per report. Human review, images, multilingual writing, long-form coherence and repair of more complex layouts would need separate trials. Local expansion and rendering were timed separately. [Earlier agent study](../../bench/agents/results/2026-11-28/README.md) · [Agent plan](../../docs/agents/plan.md) · [Local timings](../../bench/agents/tokens/README.md)
