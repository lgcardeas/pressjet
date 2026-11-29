# Claude Code and Codex spend less on PDFs with Pressjet

Across four PDF tasks, **Claude Code used 38.7% fewer output tokens, 11.7% less total input and
29.0% less time with Pressjet, and Codex used 52.8% fewer output tokens, 37.5% less total input and
45.0% less time.** All 20 Pressjet PDFs of each agent passed the independent checks. These figures
cover the whole session, from reading the brief to producing and checking the file.
[Study](../bench/agents/results/2026-11-29-phase2/README.md)

## What was measured

Each agent produced a 140-line invoice, a report with a table and a running header, a technical
data sheet and a contract, five times with its own tools and five times with Pressjet available.
The prompt never mentions Pressjet. The task files, prompt, model and installed PDF libraries were
the same in both conditions. Codex ran with a home that held only its login, so no skill installed
on the benchmark machine reached either condition.

| Agent and workflow | PDFs passing | Total input | Fresh input | Output | Time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Claude Code default | 20/20 | 120,178 | 12,268 | 2,441 | 19.9 s |
| Claude Code with Pressjet | 20/20 | 106,155 | 6,595 | 1,497 | 14.1 s |
| Codex default | 19/20 | 139,288 | 9,996 | 2,178 | 51.9 s |
| Codex with Pressjet | 20/20 | 86,998 | 10,428 | 1,028 | 28.5 s |

Total input includes cache reads; fresh input excludes them. In the interleaved run, where both
conditions alternated, Claude Code's estimated cost fell 11.1%. The Pressjet sessions in the table
were rerun as a separate batch after a fix and started with a warm prompt cache, so their fresh
input and cost are not compared. [Per-run CSV](../bench/agents/results/2026-11-29-phase2/runs.csv)

## Why the earlier result was different

On 28 November, Claude Code used 27.8% more input with Pressjet, and Codex's 26.0% input saving
compared against a default that read a ReportLab skill installed on the benchmark machine. The
session transcripts showed where the tokens went:

- The skill added about 3,600 tokens to Claude Code's context, read again on every later turn.
- Agents checked the PDF with pdftotext or page images, a turn or more each time.
- Every Codex session first called `python`, which the host does not have.
- No property gave a header that starts on page 2, so agents guessed and searched the guide.

The changes: a skill that adds about 1,650 tokens and points to `pressjet guide <topic>`; one command,
`pressjet render build.py -o out.pdf`, that runs the script, renders and lists each page's first
and last line; a `table` node; and `hideOnFirstPage`. A study with the first two changes alone
measured 17.0% less input and 29.4% less output for Claude Code.
[28 November study](../bench/agents/results/2026-11-28-matched/README.md) ·
[Short skill only](../bench/agents/results/2026-11-29-clean/README.md)

## Scope

Claude Code 2.1.310 with Sonnet 5.5 and Codex CLI 0.164.0 with GPT-6.1 Terra, on one host. Five
repetitions of four documents is limited evidence for other documents, models or machines.
Poppler checked selectable text, pagination and selected layout properties; the PDFs are
available for visual inspection.
