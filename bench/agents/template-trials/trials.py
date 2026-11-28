"""Single-turn live authoring experiments with fresh Claude Code processes and synthetic data."""
import argparse
import concurrent.futures
import gzip
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SYSTEM = "You author documents for a PDF application. Return only the requested compact machine-readable output. No commentary, code fences or ellipses."
TASK = ("The application prints dispatch slips from {pages:[{label:string},...]}. In source order, "
        "print each label verbatim as the only text on its own A4 page. Page properties must be "
        '{"size":"A4","style":{"padding":32}}. Text properties must be {"style":{"fontSize":14}}. '
        'Set document properties to {"title":"Dispatch slips"}.')
ARMS = {
    "catalog": ('Select one existing layout. dispatch-list prints all labels as a list on a flowing page; '
                'dispatch-slips prints each label as a separate A4 dispatch slip in the specified style. '
                'The app supplies the data and handles rendering. Reply with the layout ID only.'),
    "native": ("Return the complete Pressjet native JSON document. Every node is an object with type "
               "(document, page or text), properties and children. Document children are pages, page "
               "children are text nodes, text children are strings. Here are the source values:"),
    "template": ("Return a reusable Pressjet template JSON object with v:1 and root. Each node is "
                 '["document"|"page"|"text", optional native properties object, ...children]. '
                 '["each","key",node] repeats a child in order for records in the current object\'s array. '
                 'Inside text, ["field","key"] inserts the current record\'s scalar. The app supplies the data.'),
    "script": ("Return a reusable JavaScript arrow function of data using the provided native SDK builders "
               "document(properties,...pages), page(properties,...children) and text(properties,...strings). "
               "The app calls the function with the data. Return the function expression only."),
}


def records(count):
    # Deterministic, opaque identifiers prevent replacing actual values with predictable counters.
    return {"pages": [{"label": "Dispatch " + hashlib.sha256(f"pressjet-test/{i}".encode()).hexdigest()[:12]}
                      for i in range(count)]}


def prompt(arm, count):
    result = TASK + "\n" + ARMS[arm]
    if arm == "native":
        result += "\n" + json.dumps(records(count), separators=(",", ":"))
    return result


def query(task, model, timeout, cli_version):
    record = {"requestedModel": model, "cliVersion": cli_version}
    command = [
        "claude", "-p", "--model", model, "--effort", "low", "--tools", "", "--strict-mcp-config",
        "--setting-sources", "project", "--disable-slash-commands", "--no-session-persistence",
        "--system-prompt", SYSTEM, "--output-format", "json",
    ]
    env = {key: os.environ[key] for key in ["HOME", "PATH", "USER", "LANG"] if key in os.environ}
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="pressjet-synthetic-") as work:
        try:
            response = subprocess.run(command, input=task, cwd=work, env=env, timeout=timeout,
                                      capture_output=True, text=True)
            result = json.loads(response.stdout)
            if response.returncode or result.get("is_error"):
                raise RuntimeError(str(result.get("result", "model request failed"))[:250])
            usage = result["usage"]
            usage_fields = ["input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens"]
            record.update({"usage": {k: usage[k] for k in usage_fields},
                           "thinkingTokens": usage.get("output_tokens_details", {}).get("thinking_tokens"),
                           "model": list(result["modelUsage"]), "turns": result["num_turns"],
                           "stopReason": result.get("stop_reason"), "answer": result["result"]})
        except (subprocess.TimeoutExpired, RuntimeError, ValueError) as exc:
            record["generationError"] = type(exc).__name__ if isinstance(exc, subprocess.TimeoutExpired) else str(exc)
    record["modelWallSeconds"] = round(time.monotonic() - started, 3)
    return record


def generate(cell, model, timeout, cli_version):
    arm, count, rep = cell
    record = query(prompt(arm, count), model, timeout, cli_version)
    record.update(arm=arm, pages=count, repetition=rep)
    print(f"{arm} {count} #{rep} {record['modelWallSeconds']}s", flush=True)
    return record


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", required=True, type=Path)
    cli.add_argument("--model", default="claude-sonnet-5-5")
    cli.add_argument("--repetitions", type=int, default=2)
    cli.add_argument("--pages", nargs="+", type=int, default=[1, 200])
    cli.add_argument("--arms", nargs="+", choices=ARMS, default=list(ARMS))
    cli.add_argument("--jobs", type=int, default=3)
    cli.add_argument("--timeout", type=int, default=720)
    args = cli.parse_args()
    CLI_VERSION = subprocess.check_output(["claude", "--version"], text=True).strip()
    args.out.mkdir(exist_ok=True, parents=True)
    cells = [(arm, count, rep) for rep in range(1, args.repetitions + 1) for count in args.pages for arm in args.arms]
    random.Random(42).shuffle(cells)
    with gzip.open(args.out / "observations.jsonl.gz", "xt", encoding="utf-8") as stream:
        with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
            calls = pool.map(lambda cell: generate(cell, args.model, args.timeout, CLI_VERSION), cells)
            for record in calls:
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")
                stream.flush()
