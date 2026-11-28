"""Count exact tokens of simulated single-turn authoring payloads and time the real SDK."""

import argparse
import csv
import hashlib
import json
import os
import platform
import random
import statistics
import subprocess
import tempfile
from importlib.metadata import version
from pathlib import Path

import tiktoken

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ENCODINGS = ("o200k_base", "cl100k_base")


def save_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def snapshot(folder, output, counts):
    tokens, timing, checks, samples, comparisons = [], [], [], [], []
    encodings = [tiktoken.get_encoding(name) for name in ENCODINGS]
    for workload in ("ledger", "prose"):
        for n in counts:
            base = folder / f"{workload}-{n}"
            cases = json.loads(Path(f"{base}-messages.json").read_text())
            for case in cases:
                for enc in encodings:
                    counts_in = [
                        len(enc.encode_ordinary(prompt))
                        for prompt, reply in case["calls"]
                    ]
                    counts_out = [
                        len(enc.encode_ordinary(reply))
                        for prompt, reply in case["calls"]
                    ]
                    tokens.append(
                        {
                            "workload": workload,
                            "pages": n,
                            "arm": case["arm"],
                            "encoding": enc.name,
                            "calls": len(counts_in),
                            "input": sum(counts_in),
                            "output": sum(counts_out),
                            "max_input_per_call": max(counts_in),
                            "max_output_per_call": max(counts_out),
                        }
                    )
            result = json.loads(Path(f"{base}-render.json").read_text())
            checks.append(
                {
                    "workload": workload,
                    "pages": n,
                    "pdf_bytes": result["pdf_bytes"],
                    "sha256": result["sha256"],
                }
            )
            for sample in result["times"]:
                samples.append(
                    dict(
                        workload=workload,
                        pages=n,
                        **{
                            k: round(v, 4) if isinstance(v, float) else v
                            for k, v in sample.items()
                        },
                    )
                )
            for mode in ("native", "inline", "bound"):
                arm = [s for s in result["times"] if s["mode"] == mode]
                row = {
                    "workload": workload,
                    "pages": n,
                    "arm": mode,
                    "trials": len(arm),
                }
                for col in ("prepare_ms", "render_ms", "total_ms"):
                    measured = [s[col] for s in arm]
                    row["median_" + col] = round(statistics.median(measured), 4)
                    row["sd_" + col] = round(statistics.stdev(measured), 4)
                timing.append(row)
                if mode != "native":
                    native = [s for s in result["times"] if s["mode"] == "native"]
                    deltas = [
                        (s["total_ms"] / ref["total_ms"] - 1) * 100
                        for s, ref in zip(arm, native, strict=True)
                    ]
                    rng = random.Random(1729)
                    medians = sorted(
                        statistics.median(rng.choices(deltas, k=len(deltas)))
                        for _ in range(10000)
                    )
                    comparisons.append(
                        {
                            "workload": workload,
                            "pages": n,
                            "arm": mode,
                            "paired_median_percent": round(
                                statistics.median(deltas), 3
                            ),
                            "bootstrap_lo95": round(medians[249], 3),
                            "bootstrap_hi95": round(medians[9749], 3),
                        }
                    )
    historical = []
    for sample in json.loads((folder / "historical.json").read_text()):
        for enc in encodings:
            historical.append(
                {
                    "task": sample["task"],
                    "pages": sample["pages"],
                    "encoding": enc.name,
                    "native_tokens": len(enc.encode_ordinary(sample["native"])),
                    "compact_tokens": len(enc.encode_ordinary(sample["compact"])),
                    "sha256": sample["sha256"],
                }
            )
    for name, rows in (
        ("historical", historical),
        ("tokens", tokens),
        ("timing", timing),
        ("samples", samples),
        ("pdfs", checks),
        ("paired", comparisons),
    ):
        save_rows(output / f"{name}.csv", rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", nargs="+", type=int, default=[1, 10, 50, 100, 200])
    parser.add_argument("--trials", type=int, default=18)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.trials < 2 or not all(1 <= n <= 200 for n in args.pages):
        parser.error("use at least 2 trials and 1 to 200 physical pages")
    args.output.mkdir(parents=True, exist_ok=True)
    binary = Path(
        os.environ.get("PRESSJET_BINARY") or ROOT / "target/static/release/pressjet"
    ).resolve()
    with tempfile.TemporaryDirectory() as temp:
        command = [
            "node",
            str(HERE / "render.mjs"),
            temp,
            str(args.trials),
            ",".join(str(n) for n in args.pages),
        ]
        subprocess.run(
            command, check=True, env={**os.environ, "PRESSJET_BINARY": str(binary)}
        )
        snapshot(Path(temp), args.output, args.pages)
    environment = {
        "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
        "template_js_sha256": hashlib.sha256(
            (ROOT / "sdks/typescript/dist/esm/template.js").read_bytes()
        ).hexdigest(),
        "renderer": subprocess.check_output([binary, "--version"], text=True).strip(),
        "node": subprocess.check_output(["node", "-v"], text=True).strip(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "tiktoken": version("tiktoken"),
        "encodings": ENCODINGS,
        "trials": args.trials,
        "pages": args.pages,
        "cpu_affinity": sorted(os.sched_getaffinity(0))
        if hasattr(os, "sched_getaffinity")
        else None,
        "poppler": subprocess.run(
            ["pdftotext", "-v"], check=True, capture_output=True, text=True
        ).stderr.splitlines()[0],
    }
    (args.output / "environment.json").write_text(
        json.dumps(environment, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
