# Claude Code with and without Pressjet

## Conditions and accounting

Claude Code 2.1.310 used synthetic inputs. Each condition had access to Python 3.14.4 and the same pinned libraries, including ReportLab 5.1.2, fpdf2 2.9.0, WeasyPrint 70.0, pypdf 7.2.0 and Pillow 13.0.0. The headless CLI supports an explicit model, JSON events, project configuration and control over MCP servers. [Pinned libraries](../../bench/agents/requirements.txt) · [CLI reference](https://code.claude.com/docs/en/cli-reference)

Total input adds ordinary input, cache creation and cache reads. Fresh input adds ordinary input and cache creation. The CLI's dollar estimate can differ from subscription charges. Elapsed time includes tool execution, remote service latency and decisions by the agent. Reading a skill, inspecting a source file twice or selecting a different library can change consumption. Poppler checks text and selected geometry. Editorial quality also requires judgment. [Provider accounting](https://platform.claude.com/docs/en/build-with-claude/prompt-caching#tracking-cache-performance)

## Tool choice under the neutral prompt

The 36 primary Claude sessions ran from 15:11:28 to 15:16:35 UTC on 28 November 2026 with `--agents claude --claude-model claude-sonnet-5-5 --matched --repetitions 3 --jobs 2 --timeout 480`. Each condition had three attempts per task across six tasks. Bubblewrap isolated workspaces and temporary directories. Every attempt produced a PDF and reported usage. [Protocol](../../bench/agents/results/2026-11-28-matched/README.md) · [Isolation and instrumentation](../../bench/agents/matched_runtime.py)

| Task group | Workflow | Passing PDFs | Mean total input | Mean fresh input | Mean output | Mean seconds | Mean CLI USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Four general tasks | Default | 12/12 | 114,022.92 | 11,735.08 | 2,340.50 | 20.25 | 0.0806 |
| Four general tasks | Pressjet | 11/12 | 145,705.67 | 14,901.08 | 2,202.50 | 18.96 | 0.0947 |
| One dispatch page | Default | 3/3 | 91,218 | 7,599.67 | 850 | 11.33 | 0.04724 |
| One dispatch page | Pressjet | 3/3 | 83,899.67 | 11,007 | 723.33 | 9.27 | 0.05853 |
| 200 dispatch pages | Default | 3/3 | 92,286.67 | 7,984.67 | 906 | 11.47 | 0.04941 |
| 200 dispatch pages | Pressjet | 3/3 | 84,423.67 | 11,298 | 724.67 | 8.70 | 0.05973 |

On general tasks mean output fell 5.9%, total input rose 27.8%, and estimated cost rose 17.5%. Ten default PDFs identify ReportLab and two identify WeasyPrint. All eighteen treatment PDFs, including the dispatch tasks, identify Pressjet. Each session recorded a successful native render. None invoked the template CLI. The third Pressjet report missed one check when its three column headings appeared on different lines. [Session data](../../bench/agents/results/2026-11-28-matched/runs/claude) · [Failed check](../../bench/agents/results/2026-11-28-matched/runs/claude/pressjet/report/3/run.json)

The default agent already knew how to iterate over hundreds of records with one program. That capability belongs in a comparison of complete agent workflows. Cache usage also matters for interpretation. On dispatch slips, the estimated cost rose even as both total input and output fell. Three repetitions per task on one host give limited evidence about other model versions, workloads and visual preferences. [Run-level counts](../../bench/agents/results/2026-11-28-matched/runs.csv)

## Naming the installed template

The follow-up was specified after observing the initial tool choices and before collecting guided sessions. From 15:16:36 to 15:17:15 UTC, six additional sessions received the exact command for the installed `dispatch-slips` layout. All six recorded a successful `pressjet-template render` and passed every PDF check. [Guided protocol](../../bench/agents/results/2026-11-28-guided/README.md) · [Session records](../../bench/agents/results/2026-11-28-guided/runs/claude)

| Pages | Mean total input | Mean fresh input | Mean output | Mean seconds | Mean CLI USD |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 73,245 | 7,390.33 | 362.33 | 8.67 | 0.03975 |
| 200 | 80,980.67 | 8,174 | 613.33 | 12.13 | 0.04609 |

Relative to the earlier default sessions, output fell 57.4% at one page and 32.3% at 200. At 200 pages, total input fell 12.25% and estimated cost fell 6.71%, while elapsed time rose 5.81%. The guided series used a different prompt at a later time and assumes a previously designed and reviewed layout. It includes any inspection and checking the agent chose to do. An app calling the renderer directly would measure a different operation. [Guided results](../../bench/agents/results/2026-11-28-guided/tables.md)
