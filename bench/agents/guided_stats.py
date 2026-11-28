"""Audit the guided dispatch sessions against the same-size default-agent sessions."""
import argparse
import itertools
import json
from pathlib import Path

from matched_stats import AGENTS, REPS, SCALE, audit, display, pct_saved, save_csv, summarize


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("matched", type=Path)
    cli.add_argument("guided", type=Path)
    args = cli.parse_args()
    guided = sorted((args.guided / "runs").glob("*/*/*/*/run.json"))
    expected = set(itertools.product(AGENTS, ("pressjet",), SCALE, REPS))
    keys = {(p.parents[3].name, p.parents[2].name, p.parents[1].name, int(p.parent.name)) for p in guided}
    if keys != expected or len(guided) != len(keys):
        cli.error("Expected exactly three guided sessions per agent at each dispatch size")
    rows = []
    for path in guided:
        if json.loads(path.read_text()).get("presetHint") is not True:
            raise ValueError(f"Missing guided prompt flag in {path}")
        rows.append(audit(path))
    save_csv(args.guided / "runs.csv", rows)
    summaries, results = [], []
    for agent, name in AGENTS.items():
        for task in SCALE:
            baseline = [audit(args.matched / "runs" / agent / "baseline" / task / str(i) / "run.json")
                        for i in REPS]
            treatment = [r for r in rows if r["agent"] == agent and r["task"] == task]
            before = summarize(baseline, agent, task, "default")
            after = summarize(treatment, agent, task, "guided")
            summaries.extend([before, after])
            def compared(key, fmt=",.0f"):
                return f"{display(before[key], fmt)} → {display(after[key], fmt)}"
            saved = pct_saved(before["output"], after["output"]) if after["output"] is not None else None
            results.append(f"| {name} | {task.split('-')[1]} | {compared('verified')} | {compared('input')} | "
                           f"{compared('freshInput')} | {compared('output')} | {display(saved, '.1f')}% | "
                           f"{compared('seconds', '.1f')} | {compared('usd', '.4f')} |")
    save_csv(args.guided / "summary.csv", summaries)
    lines = ["# Default versus instructed template reuse", "",
             "Arithmetic means per assigned session, default → guided. Each condition has three attempts per cell. "
             "The default observations come from the [primary study](../" + args.matched.name + "/README.md).", "",
             "| Agent | Pages | Verified out of 3 | Input | Fresh input | Output | Output saved | Seconds | CLI USD |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |", *results, "",
             f"Audited successful template invocations in {sum(r['usedTemplate'] for r in rows)}/{len(rows)} "
             "guided attempts. Raw totals include cached input. The public CSV and individual events preserve the provider's counters."]
    (args.guided / "tables.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
