"""Turns the runs of a benchmark into Markdown tables.

    python3 bench/agents/report.py 2026-11-28            # prints the tables
    python3 bench/agents/report.py 2026-11-28 --csv      # one line per run, for your own analysis

Every number is the median of the runs of its cell, shown beside the lowest and highest when they
differ. "Correct" counts the runs whose PDF passed every check of `verify.py`.
"""

import csv
import json
import pathlib
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parent
AGENTS = {"claude": "Claude Code", "codex": "Codex"}
ARMS = {"baseline": "alone", "pressjet": "with Pressjet"}


def load(name: str) -> list[dict]:
    return [json.loads(path.read_text()) for path in sorted((HERE / "results" / name / "runs").rglob("run.json"))]


def spread(values: list[float], unit: str = "", scale: float = 1.0, digits: int = 0) -> str:
    values = [value * scale for value in values if value is not None]

    if not values:
        return "n/a"

    show = lambda value: f"{value:,.{digits}f}{unit}"
    middle = statistics.median(values)

    if min(values) == max(values):
        return show(middle)

    return f"{show(middle)} ({show(min(values))} to {show(max(values))})"


def cell_rows(runs: list[dict]) -> list[str]:
    lines = [
        "| Agent | Task | Arm | Runs | Correct | Checks passed | Output tokens | Input tokens | Tool calls | Time |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    keys = sorted({(run["agent"], run["task"], run["arm"]) for run in runs})

    for agent, task, arm in keys:
        cell = [run for run in runs if (run["agent"], run["task"], run["arm"]) == (agent, task, arm)]
        correct = sum(run["verify"]["ok"] for run in cell)
        passed = sum(run["verify"]["passed"] for run in cell)
        total = sum(run["verify"]["total"] for run in cell)

        lines.append(
            f"| {AGENTS[agent]} | {task} | {ARMS[arm]} | {len(cell)} | {correct} of {len(cell)} | {passed} of {total} | "
            f"{spread([run['outputTokens'] for run in cell])} | {spread([run['inputTokens'] for run in cell], 'k', 0.001)} | "
            f"{spread([run['toolCalls'] for run in cell])} | {spread([run['seconds'] for run in cell], ' s')} |"
        )

    return lines


def summary_rows(runs: list[dict]) -> list[str]:
    lines = [
        "| Agent | Arm | Runs | Correct | Checks passed | Output tokens per run | Input tokens per run | Time per run | Cost per run |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for agent in sorted({run["agent"] for run in runs}):
        for arm in ARMS:
            cell = [run for run in runs if run["agent"] == agent and run["arm"] == arm]

            if not cell:
                continue

            mean = lambda name: statistics.mean(run[name] for run in cell)
            costs = [run["costUsd"] for run in cell if run.get("costUsd") is not None]
            passed = sum(run["verify"]["passed"] for run in cell)
            total = sum(run["verify"]["total"] for run in cell)
            cost = f"${statistics.mean(costs):.2f}" if costs else "n/a"

            lines.append(
                f"| {AGENTS[agent]} | {ARMS[arm]} | {len(cell)} | {sum(run['verify']['ok'] for run in cell)} of {len(cell)} | "
                f"{passed} of {total} ({100 * passed / total:.0f}%) | {mean('outputTokens'):,.0f} | {mean('inputTokens') / 1000:,.0f}k | "
                f"{mean('seconds'):,.0f} s | {cost} |"
            )

    return lines


def failure_rows(runs: list[dict]) -> list[str]:
    lines = ["| Agent | Arm | Task | Check | Runs failing |", "| --- | --- | --- | --- | ---: |"]
    counts: dict[tuple, int] = {}
    sizes: dict[tuple, int] = {}

    for run in runs:
        cell = (run["agent"], run["arm"], run["task"])
        sizes[cell] = sizes.get(cell, 0) + 1

        for check in run["verify"]["checks"]:
            if not check["pass"]:
                counts[(*cell, check["check"])] = counts.get((*cell, check["check"]), 0) + 1

    for (agent, arm, task, check), count in sorted(counts.items()):
        lines.append(f"| {AGENTS[agent]} | {ARMS[arm]} | {task} | `{check}` | {count} of {sizes[(agent, arm, task)]} |")

    return lines


def write_csv(runs: list[dict]) -> None:
    fields = ["agent", "arm", "task", "repetition", "model", "seconds", "timedOut", "failed", "inputTokens",
              "cachedInputTokens", "outputTokens", "costUsd", "turns", "toolCalls", "usedPressjet", "usedSkill"]
    writer = csv.writer(sys.stdout)

    writer.writerow(fields + ["correct", "checksPassed", "checksTotal", "pages", "failedChecks"])

    for run in runs:
        failed = " ".join(check["check"] for check in run["verify"]["checks"] if not check["pass"])
        result = run["verify"]

        writer.writerow([run.get(field) for field in fields] + [result["ok"], result["passed"], result["total"], result["pages"], failed])


def main() -> int:
    runs = load(sys.argv[1])

    if "--csv" in sys.argv:
        write_csv(runs)

        return 0

    models = sorted({f"{AGENTS[run['agent']]}: {run['model']}" for run in runs if run.get("model")})
    adoption = [run for run in runs if run["arm"] == "pressjet"]

    print(f"{len(runs)} runs. Models: {'; '.join(models)}.")
    print(f"Runs of the Pressjet arm that called `pressjet`: {sum(run['usedPressjet'] for run in adoption)} of {len(adoption)}.\n")
    print("### Per agent\n")
    print("\n".join(summary_rows(runs)))
    print("\n### Per task\n")
    print("\n".join(cell_rows(runs)))
    print("\n### Failed checks\n")
    print("\n".join(failure_rows(runs)))

    return 0


if __name__ == "__main__":
    sys.exit(main())
