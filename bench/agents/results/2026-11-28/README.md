# Run of 2026-11-28

16 runs: Claude Code and Codex, alone and with Pressjet, on four tasks, one repetition each.

| | |
| --- | --- |
| Claude Code | 2.1.310, model `claude-sonnet-5-5` (`--model sonnet`) |
| Codex | codex-cli 0.164.0, model `gpt-6.1-terra` (its default with `--ignore-user-config`), reasoning effort none |
| Pressjet | this repository at the commit that adds this folder; static Linux binary from `scripts/build-binary.sh` |
| Libraries on `PYTHONPATH`, both arms | [requirements.txt](../../requirements.txt) |
| Machine | Linux x86-64, 12 logical CPUs, 30 GiB; poppler 26.01 for the checks |
| Parallel runs | 3 |

- [tables.md](tables.md): the tables `report.py` prints.
- [runs.csv](runs.csv): one line per run.
- [first-pages.png](first-pages.png): the first page of the report (top) and of the invoice
  (bottom); left to right: Claude Code alone, Claude Code with Pressjet, Codex alone, Codex with
  Pressjet.
- `runs/<agent>/<arm>/<task>/1/`: `run.json`, `out.pdf`, `transcript.jsonl.gz`, `work/`.

## What to know before reading the numbers

- **One repetition per cell.** Differences between two single runs can be chance. The per-agent
  rows average four tasks; no row here supports a claim about a single task.
- **Codex alone was not bare.** On this machine Codex has a third-party `pdf` skill installed for
  the user (it teaches ReportLab). Codex read it in the baseline runs, and read both it and the
  Pressjet skill in the Pressjet runs, which is why its input tokens are higher with Pressjet.
  The text of that skill is omitted from the transcripts; it is not ours to publish.
- **Claude Code wrote its script outside the run's folder** (`/tmp`) in the Pressjet runs, so
  `work/` is empty there. The script is in the transcript.
- **A pilot came first.** One Claude Code run on the data sheet (`../pilot`) produced a heading
  printed over the line below it: a `lineHeight` set on the page was inherited as points. The
  engine was changed so the multiple is inherited, as in CSS, and a `cramped_lines` diagnostic
  was added, before the 16 runs. The tasks and checks were not changed.
- **One message changed after the runs.** Two runs wrote `fixed` inside `style` and were told
  only to remove it. The report now says to move it into `properties`. Nothing else in the binary
  differs from the one the runs used.
- **Transcripts are edited in three ways only**: machine paths are replaced, UUIDs are zeroed,
  and the output of commands that printed a skill installed on the machine is omitted.
