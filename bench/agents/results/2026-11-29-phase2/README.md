# Table node and running headers, 29 November 2026

This study repeats the [phase 1 replication](../2026-11-29-clean/README.md) after two changes to
the document format and one to the skill:

- a `table` node: `columns` and `rows` become a table whose header repeats on every page and
  whose rows never split, so the agent writes no row or cell helpers;
- `hideOnFirstPage` on a fixed node, for a running header that starts on page 2 (the report task
  asks for one);
- the skill's example uses both, and tells the agent to fix warnings as well as errors.

Codex ran with a home that held only its login (`--clean-home`); Claude Code with project
settings only.

## Results

Means per assigned attempt, five repetitions of four tasks in each condition. Total input includes
cache reads; fresh input excludes them. USD is Claude Code's own estimate; Codex reports none.

| Agent | Workflow | PDFs passing | Total input | Fresh input | Output | Time | USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Code | Default | 20/20 | 120,178 | 12,268 | 2,441 | 19.9 s | $0.0843 |
| Claude Code | Pressjet | 20/20 | 106,155 | 6,595 | 1,497 | 14.1 s | $0.0513 |
| Codex | Default | 19/20 | 139,288 | 9,996 | 2,178 | 51.9 s | — |
| Codex | Pressjet | 20/20 | 86,998 | 10,428 | 1,028 | 28.5 s | — |

With Pressjet, **Claude Code used 11.7% less total input, 38.7% less output and 29.0% less time.
Codex used 37.5% less total input, 52.8% less output and 45.0% less time.** Every task improved
for both agents, and every Pressjet PDF passed its checks. The one failure was a default Codex
invoice whose totals fell alone on a last page without the table header.

**Read Claude Code's fresh input and cost with care.** The Pressjet sessions in the table ran as a
separate batch after the default ones (see Method), so they started with the prompt cache already
warm and wrote less to it. In the first, interleaved batch of this study, where both conditions
alternated, Claude Code's estimated cost fell 11.1% and its fresh input rose 5.2%; total input
(−19.6%), output (−38.7%) and time (−31.0%) moved as in the table. Total input, output and time do
not depend on cache writes, so they compare across batches; fresh input and USD do not.

| Task | Claude Code input | Claude Code output | Claude Code time | Codex input | Codex output | Codex time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Invoice | −15% | −39% | −28% | −45% | −62% | −54% |
| Report | −1% | −47% | −38% | −44% | −55% | −47% |
| Data sheet | −22% | −47% | −36% | −21% | −46% | −38% |
| Contract | −9% | −20% | −13% | −34% | −43% | −36% |

Against phase 1, the report task no longer costs Claude Code more than its default workflow (input
went from +17% to −1%): `hideOnFirstPage` answered the running header the agents had guessed at.

## Method

```bash
python3 bench/agents/run.py --name 2026-11-29-phase2 --agents codex claude \
  --tasks invoice report datasheet contract --repetitions 5 --jobs 2 --timeout 480 \
  --matched --clean-home --claude-model claude-sonnet-5-5 --codex-model gpt-6.1-terra \
  --libraries "$PWD/bench/agents/.pylibs"
```

The first batch ran all 80 sessions interleaved. In it, four of five Claude Code invoices with
Pressjet ended with the totals alone on a sixth page: the table's default row padding (3 pt) was
taller than the rows agents wrote by hand, and the agents stopped at a `sparse_last_page` warning
the skill did not tell them to fix. The default became 2 pt and the skill now says to fix
warnings. The 40 Pressjet sessions were deleted and run again with `--arms pressjet --resume`; the
40 default sessions of the first batch are kept, since nothing in them depends on Pressjet.

Claude Code 2.1.310 with `claude-sonnet-5-5` and Codex CLI 0.164.0 with `gpt-6.1-terra`, on one
host, two sessions at a time. Usage events and PDFs are under `runs/`; `runs.csv` lists every
session. `verify.py` checks the PDFs with poppler, without Pressjet. Five repetitions per cell on
one host is limited evidence for other documents, models or machines.
