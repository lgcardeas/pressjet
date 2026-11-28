# Codex used fewer tokens to export PDFs with Pressjet

Across four PDF tasks, **Codex used 47.2% fewer output tokens and finished 38.7% faster with Pressjet**. All 12 documents in each configuration passed the PDF checks. Claude Code showed a different pattern. Its mean output fell 5.9%, total input rose 27.8%, and its CLI estimated a 17.5% higher cost per attempt. These figures cover the whole session, from reading the brief to producing and checking the file. The primary study ran 72 sessions. A further 12 tested explicit reuse of an application template. [Primary study](../bench/agents/results/2026-11-28-matched/README.md) · [Template reuse study](../bench/agents/results/2026-11-28-guided/README.md)

## What the agents chose

Each agent received the same synthetic data, instructions and local PDF libraries in its default environment and its Pressjet environment. The brief left tool selection to the agent. On the four general tasks, a 140-line invoice, a report with a table, a data sheet and a contract, all 12 default Codex PDFs identified ReportLab as their producer. Claude Code used ReportLab ten times and WeasyPrint twice. When Pressjet was available, the agents used it in all 24 general-task sessions. Another 24 primary sessions produced one or 200 pages of dispatch slips. [PDFs and producers by session](../bench/agents/results/2026-11-28-matched/runs.csv)

| Agent and configuration | PDFs passing all checks | Total input tokens | Fresh input tokens | Output tokens | Elapsed time | Estimated USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Codex default | 12/12 | 214,821 | 18,042 | 2,440.8 | 57.33 s | Unreported |
| Codex with Pressjet | 12/12 | 158,904 | 18,701 | 1,287.9 | 35.15 s | Unreported |
| Claude Code default | 12/12 | 114,023 | 11,735 | 2,340.5 | 20.25 s | $0.0806 |
| Claude Code with Pressjet | 11/12 | 145,706 | 14,901 | 2,202.5 | 18.96 s | $0.0947 |

Each mean includes all twelve assigned attempts, three per task. Total input includes cache reads. Fresh input excludes those reads and includes cache writes. Elapsed time covers model calls, network latency, tool use and the agent's local checks. Claude's CLI estimates usage in dollars. Subscription billing can differ. Codex reports token counts only. [Means, costs and check results](../bench/agents/results/2026-11-28-matched/summary.csv)

## Codex reduced output in all twelve pairs

Codex used fewer output tokens in **every matched task and repetition**. The descriptive 95% interval for mean output savings was **44.4% to 50.1%**. Total input fell 26.0% while fresh input rose 3.7%. Mean input and output combined fell from 217,261 to 160,192 tokens per attempt. For the invoice alone, mean output fell from 3,414 to 1,307 tokens and elapsed time from 74.5 to 34.5 seconds. [Per-task results](../bench/agents/results/2026-11-28-matched/tables.md)

![Total input and output tokens for individual Claude Code and Codex sessions, grouped by task and available tools](../bench/agents/results/2026-11-28-matched/tokens-by-task.png)

For Claude Code, the interval for mean output change ranged from an **11.1% increase to a 20.8% reduction**. Sessions finished 6.4% faster on average and used more fresh input in every pair. In one Pressjet report, the “Loads delivered” column heading wrapped onto a second line. The PDF contained the heading and the data, but failed the check that the headings shared a line. Across the primary study, **71 of 72 PDFs passed all checks, and 611 of 612 individual checks passed**. [Paired intervals](../bench/agents/results/2026-11-28-matched/paired.csv) · [PDF with the wrapped heading](../bench/agents/results/2026-11-28-matched/runs/claude/pressjet/report/3/out.pdf)

## Reusing a layout for 200 pages

The default agents wrote programs that looped over dispatch records. At 200 pages they averaged **906 output tokens for Claude Code and 875 for Codex**. When Pressjet was available, the means fell to **725 and 652**. All twelve Pressjet dispatch sessions used the native renderer. None independently invoked the installed template command that matched the task. [Recorded render operations](../bench/agents/results/2026-11-28-matched/runs.csv)

In the follow-up, the app supplied the exact template command. All twelve agents invoked it and delivered a PDF that passed. For **200 pages**, Claude Code averaged **613 output tokens** and **80,981 total input tokens**, down from 906 and 92,287 in the earlier default sessions. Its estimated cost fell from $0.0494 to $0.0461, while elapsed time rose from 11.47 to 12.13 seconds. Codex averaged **622 output tokens** and **108,248 total input tokens**, down from 875 and 126,810. Its elapsed time fell from 27.9 to 20.4 seconds. For one page, naming the template reduced output from 850 to 362 tokens for Claude and from 837 to 532 for Codex. This follow-up reused the original default observations and assumed the app already had a reviewed layout. [Guided-session results](../bench/agents/results/2026-11-28-guided/tables.md)

An earlier format experiment measured **99.47% output savings** under a different brief. Claude had to emit either the entire 200-page JSON tree or a template for the app to populate. Median output fell from 15,787 tokens to 83. In the end-to-end benchmark, default agents could also write short programs to generate many pages. The end-to-end figures answer how much an agent saved when it could choose its tools. [Format experiment and model responses](../bench/agents/template-trials/README.md)

## Scope of the result

The four-task finding applies to Claude Code 2.1.310 with Sonnet 5.5 and Codex CLI 0.164.0 with GPT-6.1 Terra on one host. The intervals resample pairs within each fixed task and describe variation among those repetitions. Three repetitions per configuration and four general tasks provide limited evidence about other documents or models. Poppler checked selectable text, pagination and selected layout properties. The original PDFs are available for visual inspection. [Methods, environment and reproduction](../bench/agents/results/2026-11-28-matched/README.md) · [Claude Code notes](../research_notes/pdf-agent-benchmark/claude.md) · [Codex notes](../research_notes/pdf-agent-benchmark/codex.md) · [Statistical notes](../research_notes/pdf-agent-benchmark/statistics.md)
