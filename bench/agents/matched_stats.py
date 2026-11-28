"""Audit the replicated default-vs-Pressjet PDF study and regenerate all numeric tables.

Run from any directory: python3 bench/agents/matched_stats.py [result-folder]
Requires the saved CLI events, task fixtures, PDFs, and Poppler. No model calls.
"""

import argparse
import csv
import gzip
import hashlib
import itertools
import json
import math
import random
import statistics
import subprocess
from collections import Counter
from pathlib import Path

import verify

HERE = Path(__file__).resolve().parent
GENERAL = ("invoice", "report", "datasheet", "contract")
SCALE = ("dispatch-1", "dispatch-200")
AGENTS = {"claude": "Claude Code", "codex": "Codex"}
ARMS = ("baseline", "pressjet")
PRIMARY = ("input", "freshInput", "cachedInput", "output", "totalTokens", "seconds", "usd")
REPS = (1, 2, 3)
BOOTSTRAP_DRAWS = 10_000


def counters(agent, events):
    """Independently read the CLI events, including cache creation in fresh input."""
    if agent == "claude":
        finals = [e for e in events if e.get("type") == "result"]
        if len(finals) > 1:
            raise ValueError("Multiple Claude result events")
        usage = finals[0].get("usage") if finals else None
        if usage and {"input_tokens", "output_tokens"} <= usage.keys():
            cached = usage.get("cache_read_input_tokens", 0)
            fresh = usage["input_tokens"] + usage.get("cache_creation_input_tokens", 0)
            return fresh + cached, cached, usage["output_tokens"], finals[0].get("total_cost_usd"), finals[0].get("num_turns")
    else:
        turns = [e for e in events if e.get("type") == "turn.completed"]
        usages = [turn.get("usage", {}) for turn in turns]
        if usages and all({"input_tokens", "cached_input_tokens", "output_tokens"} <= u.keys() for u in usages):
            sums = [sum(u[k] for u in usages) for k in ("input_tokens", "cached_input_tokens", "output_tokens")]
            return sums[0], sums[1], sums[2], None, len(turns)
    return None, None, None, None, None


def verify_outcome(record, task, pdf):
    result = verify.verify(json.loads((HERE / "tasks" / task / "checks.json").read_text()), str(pdf))
    saved = record["verify"]
    def score(card):
        return (card["ok"], card["pages"], card["passed"], card["total"],
                [(q["check"], q["pass"]) for q in card["checks"]])
    if score(result) != score(saved):
        raise ValueError(f"Saved and recomputed quality differ: {pdf.parent}")
    return result


def audit(path):
    record = json.loads(path.read_text())
    agent, arm, task, rep = path.parent.parts[-4:]
    if (agent, arm, task, int(rep)) != tuple(record[k] for k in ("agent", "arm", "task", "repetition")):
        raise ValueError(f"Cell identity differs: {path}")
    with gzip.open(path.with_name("events.jsonl.gz"), "rt") as stream:
        events = []
        for line in stream:
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    total, cached, out, usd, turns = counters(agent, events)
    for key, value in (("inputTokens", total), ("cachedInputTokens", cached), ("outputTokens", out), ("costUsd", usd)):
        if value is not None and record.get(key) != value:
            raise ValueError(f"CLI counter {key} disagrees with {path}")
    if record["usageReported"] != (total is not None):
        raise ValueError(f"Terminal usage availability disagrees with {path}")
    if agent == "claude":
        calls = sum(e.get("type") == "tool_use" for e in events)
    else:
        calls = sum(e.get("type") == "item.completed" and e["item"]["type"] not in {"agent_message", "reasoning"}
                    for e in events)
    if calls != record["toolCalls"]:
        raise ValueError(f"Tool call count disagrees with {path}")
    usage_complete = total is not None and not record["timedOut"]
    if agent == "codex" and any(e.get("type") == "turn.failed" for e in events):
        usage_complete = False
    if total is not None and (total < cached or out < 0):
        raise ValueError(f"Inconsistent token counters in {path}")
    if total is None and not (record["failed"] or record["timedOut"]):
        raise ValueError(f"Completed run has no usable terminal counters: {path}")
    operations = record["rendererOperations"]
    used_template = operations.get("pressjet-template render (0)", 0) > 0
    rendered = operations.get("pressjet render (0)", 0) > 0 or used_template
    if rendered != record["usedPressjet"]:
        raise ValueError(f"Renderer invocation count disagrees with {path}")
    pdf = path.with_name("out.pdf")
    result = verify_outcome(record, task, pdf)
    producer = digest = None
    if pdf.exists():
        meta = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, timeout=120)
        producer = next((line.split(":", 1)[1].strip() for line in meta.stdout.splitlines()
                         if line.startswith("Producer:")), None)
        digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    return {
        "agent": agent, "arm": arm, "task": task, "rep": int(rep), "model": record["model"],
        "input": total, "cachedInput": cached, "freshInput": total - cached if total is not None else None,
        "output": out, "totalTokens": total + out if total is not None else None,
        "seconds": record["seconds"], "usd": usd, "usageComplete": usage_complete,
        "cliTurns": turns, "toolCalls": record["toolCalls"],
        "failedCLI": record["failed"], "timedOut": record["timedOut"], "exitCode": record["exitCode"],
        "usedPressjet": rendered, "usedTemplate": used_template,
        "rendererOperations": json.dumps(operations, sort_keys=True, separators=(",", ":")),
        "verified": result["ok"], "passed": result["passed"], "checks": result["total"],
        "failedChecks": " ".join(c["check"] for c in result["checks"] if not c["pass"]),
        "pages": result["pages"], "producer": producer, "pdfSHA256": digest,
        "artifacts": f"runs/{agent}/{arm}/{task}/{rep}/",
    }


def save_csv(path, records):
    with path.open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, records[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def quantities(rows):
    amounts = {}
    for metric in PRIMARY:
        values = [r[metric] for r in rows]
        complete = metric == "seconds" or all(r["usageComplete"] for r in rows)
        amounts[metric] = sum(values) if complete and all(v is not None for v in values) else None
    return amounts


def summarize(rows, agent, group, arm):
    n = len(rows)
    good = sum(r["verified"] for r in rows)
    totals = quantities(rows)
    return {
        "agent": agent, "group": group, "arm": arm, "attempts": n, "verified": good,
        "passed": sum(r["passed"] for r in rows), "checks": sum(r["checks"] for r in rows),
        "incompleteUsage": sum(not r["usageComplete"] for r in rows),
        "usedPressjet": sum(r["usedPressjet"] for r in rows), "usedTemplate": sum(r["usedTemplate"] for r in rows),
        "failedCLI": sum(r["failedCLI"] for r in rows), "timedOut": sum(r["timedOut"] for r in rows),
        **{k: v / n if v is not None else None for k, v in totals.items()},
        **{f"{k}PerVerifiedPDF": v / good if good and v is not None else None for k, v in totals.items()},
    }


def pct_saved(baseline, pressjet):
    return 100 * (baseline - pressjet) / baseline if baseline else None


def percentile(values, q):
    position = (len(values) - 1) * q
    lo = math.floor(position)
    return values[lo] + (position - lo) * (values[math.ceil(position)] - values[lo])


def effects(records, agent, group, tasks):
    pairs = [[(records[(agent, "baseline", task, i)], records[(agent, "pressjet", task, i)])
              for i in REPS] for task in tasks]
    all_pairs = list(itertools.chain.from_iterable(pairs))
    # Keep each task's weight fixed and always resample both arms at the same repetition.
    rng = random.Random(20261128)
    draws = [[index for start in range(0, len(all_pairs), len(REPS))
              for index in rng.choices(range(start, start + len(REPS)), k=len(REPS))]
             for _ in range(BOOTSTRAP_DRAWS)]
    for metric in PRIMARY:
        if metric != "seconds" and not all(b["usageComplete"] and p["usageComplete"] for b, p in all_pairs):
            continue
        before = [b[metric] for b, _ in all_pairs]
        after = [p[metric] for _, p in all_pairs]
        if any(x is None for x in before + after) or not sum(before):
            continue
        samples = []
        for draw in draws:
            change = pct_saved(sum(before[i] for i in draw), sum(after[i] for i in draw))
            if change is not None:
                samples.append(change)
        samples.sort()
        yield {
            "agent": agent, "group": group, "metric": metric, "pairs": len(all_pairs),
            "baselineMean": statistics.mean(before), "pressjetMean": statistics.mean(after),
            "savedPercent": pct_saved(sum(before), sum(after)),
            "low95": percentile(samples, 0.025) if samples else None,
            "high95": percentile(samples, 0.975) if samples else None,
            "lowerWithPressjet": sum(x < y for x, y in zip(after, before)),
        }


def display(value, fmt=",.0f"):
    return format(value, fmt) if value is not None else "—"


def tables(groups, summaries, changes, rows):
    lines = ["# Full-session results", "", "Arithmetic means per assigned export. Tokens are CLI-reported. All PDFs were rescored with Poppler.", ""]
    for group in groups:
        lines += [
            f"## {group}", "",
            "| Agent | Condition | Verified PDFs | Checks passed | Total input | Fresh input | Output | Total tokens | Seconds | USD |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for r in summaries:
            if r["group"] == group:
                lines.append(f"| {AGENTS[r['agent']]} | {r['arm']} | {r['verified']}/{r['attempts']} | {r['passed']}/{r['checks']} | "
                             + " | ".join(display(r[k]) for k in ("input", "freshInput", "output", "totalTokens"))
                             + f" | {display(r['seconds'], '.1f')} | {display(r['usd'], '.4f')} |")
        lines.append("")
        lines += ["| Agent | Metric | Savings | Descriptive 95% interval | Pairs with lower usage |",
                  "| --- | --- | ---: | ---: | ---: |"]
        for r in changes:
            if r["group"] == group:
                lines.append(f"| {AGENTS[r['agent']]} | {r['metric']} | {r['savedPercent']:+.1f}% | "
                             f"{display(r['low95'], '+.1f')}% to {display(r['high95'], '+.1f')}% | {r['lowerWithPressjet']}/{r['pairs']} |")
        lines.append("")
    lines += ["## PDF producers across all tasks", "",
              "| Agent | Condition | Producer metadata | PDFs |", "| --- | --- | --- | ---: |"]
    counts = Counter((r["agent"], r["arm"], r["producer"] or "(unavailable)") for r in rows)
    for (agent, arm, producer), n in sorted(counts.items()):
        lines.append(f"| {AGENTS[agent]} | {arm} | {producer} | {n} |")
    lines += ["", "The [per-run CSV](runs.csv) includes paths to the underlying PDFs and traces. "
              "The [summaries](summary.csv) also give resources consumed per verified PDF, with failed attempts charged to their assigned condition."]
    return "\n".join(lines) + "\n"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path, nargs="?", default=HERE / "results/2026-11-28-matched")
    folder = cli.parse_args().folder.resolve()
    paths = sorted((folder / "runs").glob("*/*/*/*/run.json"))
    expected = set(itertools.product(AGENTS, ARMS, GENERAL + SCALE, REPS))
    actual = {(p.parents[3].name, p.parents[2].name, p.parents[1].name, int(p.parent.name)) for p in paths}
    if actual != expected or len(paths) != len(expected):
        raise SystemExit(f"Incomplete or unexpected matrix: missing {len(expected-actual)}, unexpected {len(actual-expected)}.")
    rows = [audit(path) for path in paths]
    records = {(r["agent"], r["arm"], r["task"], r["rep"]): r for r in rows}
    summaries, changes = [], []
    groups = {"Four general tasks": GENERAL, **{t: (t,) for t in SCALE + GENERAL}}
    for group, tasks in groups.items():
        for agent in AGENTS:
            for arm in ARMS:
                cell = [records[agent, arm, task, i] for task in tasks for i in REPS]
                summaries.append(summarize(cell, agent, group, arm))
            changes.extend(effects(records, agent, group, tasks))
    save_csv(folder / "runs.csv", rows)
    save_csv(folder / "summary.csv", summaries)
    save_csv(folder / "paired.csv", changes)
    (folder / "tables.md").write_text(tables(groups, summaries, changes, rows))
    print(f"Audited {len(rows)} attempts. Regenerated runs.csv, summary.csv, paired.csv and tables.md.")


if __name__ == "__main__":
    main()
