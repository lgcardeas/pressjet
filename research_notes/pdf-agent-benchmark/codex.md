# PDF generation with Codex

## Environment and method

All eighteen baseline PDFs identified ReportLab as the producer. All eighteen treatment PDFs identified Pressjet. The template CLI was available in the treatment condition, but none of these sessions invoked it. [Session PDFs and events](../../bench/agents/results/2026-11-28-matched/runs/codex) · [Per-run results](../../bench/agents/results/2026-11-28-matched/runs.csv)

The harness pinned `gpt-6.1-terra`, the default model reported by Codex CLI 0.164.0 in a preflight with personal configuration disabled. The reported default reasoning effort was `none`. Each session used a fresh directory, the same Python libraries and the native `workspace-write` sandbox. Per-run temporary directories reduced interference between two concurrent workers. Primary Codex sessions ran from 15:12:31 to 15:24:28 UTC on 28 November 2026. [Environment and digests](../../bench/agents/results/2026-11-28-matched/environment.json) · [Method](../../bench/agents/results/2026-11-28-matched/README.md)

Each of six tasks ran three times in each condition. Four general documents comprised an invoice, a report, a technical data sheet and a contract. The other two tasks used the same dispatch layout at one and 200 pages. The primary prompt left the choice of library and design to the agent. [Tasks](../../bench/agents/tasks) · [Harness](../../bench/agents/run.py)

The audit added up input, cached input and output from the original JSONL `turn.completed` events across 36 primary and six guided sessions. They matched all 42 published rows. Fresh input subtracts cache reads from total input. Output includes reasoning where counted by the provider. Codex did not report a dollar cost. [CLI reference](https://developers.openai.com/codex/noninteractive/) · [Usage events](../../bench/agents/results/2026-11-28-matched/runs/codex)

Both conditions had access to a user-installed PDF skill. A local transcript audit found that all 18 baseline sessions read it, all 18 treatment sessions read the Pressjet skill, and 11 treatment sessions also read the user skill. The public evidence records event types, counters, renderer invocations and PDFs. Skill-path observations come from the private transcripts. “Default” describes this installation. Other skills or libraries could lead Codex to choose a different workflow. [Evidence policy and setup](../../bench/agents/results/2026-11-28-matched/README.md)

## Consumption in the default and Pressjet workflows

| Task group | Workflow | Sessions | Mean total input | Mean fresh input | Mean output | Mean seconds | PDFs passing |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| General documents | Default | 12 | 214,821 | 18,042 | 2,441 | 57.33 | 12 |
| General documents | Pressjet | 12 | 158,904 | 18,701 | 1,288 | 35.15 | 12 |
| One dispatch page | Default | 3 | 97,092 | 8,516 | 837 | 26.43 | 3 |
| One dispatch page | Pressjet | 3 | 96,461 | 20,173 | 392 | 15.63 | 3 |
| 200 dispatch pages | Default | 3 | 126,810 | 12,719 | 875 | 27.90 | 3 |
| 200 dispatch pages | Pressjet | 3 | 126,107 | 9,755 | 652 | 23.70 | 3 |

On general tasks, mean output fell 47.23%, total input fell 26.03%, elapsed time fell 38.68%, and fresh input rose 3.65%. All 24 general PDFs passed. Percentages use the unrounded arithmetic means across all assigned attempts. [Paired measurements](../../bench/agents/results/2026-11-28-matched/paired.csv) · [Individual sessions](../../bench/agents/results/2026-11-28-matched/runs.csv)

All 36 primary sessions returned usage and completed without a timeout or CLI error. Timing includes preparation, reads, retries and agent-selected checks. The external verifier ran after the timer stopped. The Pressjet sessions made 19 successful native render calls and twelve that exited with code 1. In each failed call, a preceding attempt to invoke the unavailable `python` command left `doc.json` missing. This host provided `python3`. Local transcripts showed attempts to use `python` in all 18 baseline sessions and 13 treatment sessions. Those attempts count toward time and usage. Invocation counts are public. The diagnosis comes from the transcript audit. [Timing code](../../bench/agents/run.py) · [Per-run operations](../../bench/agents/results/2026-11-28-matched/runs/codex) · [Instrumentation](../../bench/agents/matched_runtime.py)

On the general tasks, Codex averaged 5.67 tool calls with Pressjet and 8 by default. Turn count and cache reads may contribute to the input difference. The study cannot assign a share of the savings to either factor. The dispatch checks covered every page's content, A4 dimensions, title and basic layout properties. Font size, requested inset and aesthetic preferences require additional inspection. Three repetitions and one host limit generalization. [Verifier](../../bench/agents/verify.py)

## Explicit dispatch template

All six guided sessions successfully invoked `pressjet-template render` and delivered passing PDFs. The sessions ran from 15:24:34 to 15:25:43 UTC. At one page they averaged 88,774 total input tokens, 9,542 fresh input, 532 output and 18.73 seconds. At 200 pages they averaged 108,248 total input, 10,968 fresh input, 622 output and 20.40 seconds. The original counters matched the published evidence for each session. [Guided protocol](../../bench/agents/results/2026-11-28-guided/README.md) · [Guided results](../../bench/agents/results/2026-11-28-guided/runs.csv)

Compared with the earlier 200-page defaults, total input fell 14.64%, output fell 28.91% and time fell 26.88%. At one page the guided mean of 532 output tokens was above the 392 measured with Pressjet freely available and below the default's 837. The six default dispatch observations came from the primary study, where Codex could use ReportLab and loop over records. The guided experiment supplied a matching design and an extra instruction. Provider latency and cache conditions could vary between waves. [Primary results](../../bench/agents/results/2026-11-28-matched/runs.csv) · [Guided comparisons](../../bench/agents/results/2026-11-28-guided/tables.md) · [Earlier format experiment](../../bench/agents/template-trials/README.md)
