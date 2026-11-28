# Matched PDF benchmark, 28 November 2026

This comparison measures what a coding agent spends to **deliver a PDF**. Claude Code and Codex each receive the same task twice in fresh working directories: once with the host's ordinary PDF software available, once with the same software plus Pressjet. The unbranded prompt leaves the implementation to the agent. The agents can see their installed project skills, executables and working-directory names, so this is an open-label comparison. [Task harness](../../run.py) · [Independent PDF checks](../../verify.py)

## Results

All 72 sessions reported usage and delivered PDFs. On the four general tasks, the means below charge every attempt to the condition that received it. [All seven breakdowns and paired intervals](tables.md) · [Run-level data](runs.csv) · [Resource totals per verified PDF](summary.csv)

| Agent | Available workflow | PDFs passing all checks | Input including cached | Fresh input | Output | Seconds | CLI USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Code | Default | 12/12 | 114,023 | 11,735 | 2,340.5 | 20.25 | $0.0806 |
| Claude Code | With Pressjet | 11/12 | 145,706 | 14,901 | 2,202.5 | 18.96 | $0.0947 |
| Codex | Default | 12/12 | 214,821 | 18,042 | 2,440.8 | 57.33 | — |
| Codex | With Pressjet | 12/12 | 158,904 | 18,701 | 1,287.9 | 35.15 | — |

For Codex, mean output fell **47.2%**, total input fell **26.0%**, and elapsed time fell **38.7%**. Fresh input rose 3.7%. The paired interval for output savings was 44.4% to 50.1%. Every Codex baseline PDF identified ReportLab as its producer. For Claude Code, mean output fell **5.9%** with a paired interval from −11.1% to +20.8%. Mean total input rose 27.8%, and reported USD rose 17.5%. Ten Claude baseline PDFs used ReportLab and two used WeasyPrint on the general suite. One Pressjet-assisted report wrapped the “Loads delivered” heading onto two lines. This was the sole failed acceptance check across all sessions. [Failed report](runs/claude/pressjet/report/3/out.pdf) · [Checks](runs/claude/pressjet/report/3/run.json) · [Effects and raw endpoints](paired.csv)

All 24 dispatch PDFs passed. The ordinary agents wrote procedural generators that could already iterate over the records: at 200 pages mean output was 906 tokens for default Claude Code and 875 for default Codex. With Pressjet available it was 725 and 652, respectively. Mean input savings on the 200-page task were 8.5% and 0.6%; with only three Codex pairs its input interval crosses zero widely. All 36 treatment PDFs identified Pressjet as producer, and successful native render invocations were recorded in all 36. Neither agent chose the ready-made template CLI spontaneously. A [separate explicit-template experiment](../2026-11-28-guided/README.md) studies what happens when an application directs the agent to that installed layout. The controls here were free to choose any of the ordinary PDF workflows.

## Design and endpoints

The planned matrix has **72 attempts**: two agents × two conditions × six tasks × three repetitions. Four tasks were fixed before this replication: a 140-line invoice, a mixed-layout report, a technical data sheet and a contract. They form the equally weighted general-task suite. Two other tasks request one and 200 dispatch slips and use the same layout at different scales. Each is reported separately, because an installed starter layout matches this brief. The original 16-run study and the separate direct-template experiments use other protocols. [Original study](../2026-11-28/README.md) · [Direct-template study](../../template-trials/README.md)

The main measures are all-attempt input tokens, output tokens, wall seconds and the number of PDFs that pass every task check. Total input includes cached reads. Fresh input subtracts those reads and includes cache writes. Output uses the complete terminal provider counter, including reasoning where the provider counts it. Tokens across multiple inference steps accumulate, so reading a file in several steps can count its content several times. The CLI process wall clock includes model, network, tool and local render time. Claude's USD column uses the terminal CLI estimate; an individual subscription bill can differ. Codex omits monetary cost. [Anthropic cache accounting](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) · [Codex machine-readable events](https://developers.openai.com/codex/noninteractive/)

Each arm's mean uses every assigned attempt, including sessions that generated an incorrect PDF. The same task and repetition identify a pair. Savings use 100 × (baseline sum − Pressjet sum) / baseline sum for the fixed task set. This is the savings on an equally frequent mix of the four documents; a high-volume task contributes more tokens to the sum. Positive values favor Pressjet. For descriptive uncertainty, the analysis resamples the three paired observations *within* each task with replacement, repeats 10,000 times with a fixed seed, and takes percentile endpoints. These intervals capture variation among the observed repetitions for these particular tasks. They do not measure how the result would vary across arbitrary new tasks, models or machines. Three pairs per task offer very limited precision. The summaries also divide total spending by the number of verified PDFs, charging failures to the condition that incurred them.

The independent verifier reads the saved PDF with Poppler and rechecks every acceptance rule. An incorrect PDF remains an observed outcome. Quality is measured against the published checks; they cover text, pagination and selected geometry. For dispatch slips the scorer checks all labels page by page, physical page count, A4 portrait, PDF title, clipping and word overlap. The requested 14-point type and 32-point inset are outside the seven automated dispatch checks. Visual attractiveness also remains outside the score. The CSV includes the PDF producer from `pdfinfo` so rendering software can be identified from the output itself.

## Reproduction and data

See the [harness and fixtures](../../README.md) for the neutral prompt, tools and scoring rules. The [analysis](../../matched_stats.py) reopens the anonymized terminal event streams to check provider counters and replays the independent PDF checks. It rejects duplicate, missing or unexpected cells. Missing provider counters are left blank; an affected metric cannot support a full-suite savings claim. Public per-run evidence includes the synthetic PDF, its full verification record and a compressed JSONL ledger containing the provider usage events and tool types. Full command output and private local skill text are excluded from the public files.

Use the checked-in results to rerun the analysis offline from the repository root.

```sh
python3 bench/agents/matched_stats.py bench/agents/results/2026-11-28-matched
```

For a fresh online run, build the renderer and SDK, supply ordinary Python PDF packages to both conditions, then launch the two independent CLI batches. Choose a new result name for each replication so the archived evidence is preserved.

```sh
scripts/build-binary.sh
(cd sdks/typescript && pnpm install --frozen-lockfile && pnpm build)
libs=$(mktemp -d)
python3 -m pip install -r bench/agents/requirements.txt --target "$libs"
result="matched-$(date -u +%Y%m%dT%H%M%SZ)"
python3 bench/agents/run.py --matched --name "$result" --agents claude --claude-model claude-sonnet-5-5 \
  --tasks invoice report datasheet contract dispatch-1 dispatch-200 --repetitions 3 --jobs 2 \
  --timeout 480 --libraries "$libs" --work "$(mktemp -d)" &
claude_pid=$!
python3 bench/agents/run.py --matched --name "$result" --agents codex --codex-model gpt-6.1-terra \
  --tasks invoice report datasheet contract dispatch-1 dispatch-200 --repetitions 3 --jobs 2 \
  --timeout 480 --libraries "$libs" --work "$(mktemp -d)"
wait "$claude_pid"
python3 bench/agents/matched_stats.py "bench/agents/results/$result"
```

The timed unit is one fresh CLI process. Each agent used two workers, a seeded task order and alternating condition submission order. On 28 November 2026, Claude ran 15:11:28–15:16:35 UTC and Codex ran 15:12:31–15:24:28 UTC. The batches shared a host, and sessions could overlap. Cache reuse and provider/network latency are part of these observations. Session duration is measured per process; summing overlapping wall times does not give the total elapsed study time. All model calls used the installed agent login. Replaying the stored PDFs and usage ledgers incurs no model charges.

Claude Code 2.1.310 used the explicit model `claude-sonnet-5-5` and its default reasoning setting, project-only settings and strict MCP configuration. It ran under bubblewrap with a private `/tmp`, writable run directory and CLI state. Codex CLI 0.164.0 used its calibrated default model `gpt-6.1-terra`, default reasoning effort (`none`), ephemeral execution, ignored user configuration and its own workspace-write sandbox. User-installed Codex PDF skills were available in both conditions. The treatment added Pressjet's project skill and wrapped native and template executables on `PATH`; checks and successful render invocations are counted separately in each run. The documented baseline describes these agent installations on this machine. Neither agent supplies a single universal built-in PDF engine. [Environment and input digests](environment.json) · [Pinned PDF libraries](../../requirements.txt)

The executable used was Pressjet 0.1.0 (`da6b3cb3df8e…`). The project skill delivered with the treatment included the new template instructions and the SDK supplied the template CLI and presets. The native binary’s internal `guide` command predates that addition. Python 3.14.4 had ReportLab 5.1.2, fpdf2 2.9.0, WeasyPrint 70.0 and pypdf 7.2.0 in both conditions. The independent scorer used `pdfinfo` 26.05.0 and `pdftotext` 26.01.0. A pre-study Codex smoke test exposed a conflict between the two sandbox implementations; the measured Codex sessions ran under its own sandbox.

### Inspect the output

For a direct visual comparison, these are the first invoice repetition in each condition:
[Claude default](runs/claude/baseline/invoice/1/out.pdf) ·
[Claude with Pressjet](runs/claude/pressjet/invoice/1/out.pdf) ·
[Codex default](runs/codex/baseline/invoice/1/out.pdf) ·
[Codex with Pressjet](runs/codex/pressjet/invoice/1/out.pdf).

The [per-session chart](tokens-by-task.png) shows input and output for all 72 attempts. To regenerate it
from the archived CLI counters, install matplotlib and run
`python3 bench/agents/plot_matched.py bench/agents/results/2026-11-28-matched`.
