"""Verify recorded model answers against a native layout and Poppler, without more model calls."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

from trials import HERE, ROOT, records


def reference(data):
    def node(kind, properties, children):
        return {"type": kind, "properties": properties, "children": children}

    page_properties = {"size": "A4", "style": {"padding": 32}}
    return node("document", {"title": "Dispatch slips"},
                [node("page", page_properties, [node("text", {"style": {"fontSize": 14}}, [row["label"]])])
                 for row in data["pages"]])


def materialize(arm, answer, data, image):
    if arm == "catalog":
        options = {"dispatch-list", "dispatch-slips"}
        if answer.strip() not in options:
            raise ValueError("Unknown catalog selection")
        answer = (ROOT / "sdks/typescript/templates" / f"{answer.strip()}.json").read_text()
        arm = "template"
    if arm == "native":
        return json.loads(answer)
    # The only host mounts are built public SDK code and this runner. The model has no host secrets,
    # network, Docker socket or writable mount. The VM deadline is secondary to process isolation.
    invocation = ["docker", "run", "--rm", "-i", "--network=none", "--read-only",
                  "--cap-drop=ALL", "--security-opt=no-new-privileges", "--memory=192m",
                  "--pids-limit=32", "--user=65534:65534", "--ulimit", "cpu=5:5",
                  "-v", f"{ROOT}/sdks/typescript/dist/cjs:/sdk:ro",
                  "-v", f"{HERE}/evaluate.cjs:/evaluate.cjs:ro",
                  image, "node", "/evaluate.cjs"]
    result = subprocess.run(invocation, input=json.dumps({"arm": arm, "answer": answer, "data": data}),
                            text=True, capture_output=True, check=True, timeout=30)
    return json.loads(result.stdout)


def render(doc, executable):
    return subprocess.run([executable, "render", "-", "--quiet", "--embedded-images-only"],
                          input=json.dumps(doc).encode(), capture_output=True, check=True, timeout=45).stdout


def verify(folder, image, executable):
    rows = []
    with gzip.open(folder / "observations.jsonl.gz", "rt") as stream:
        records_by_trial = [json.loads(line) for line in stream]
    for record in sorted(records_by_trial, key=lambda r: (r["arm"], r["pages"], r["repetition"])):
        count = record["pages"]
        data = records(count)
        usage = record.get("usage", {})
        base = usage.get("input_tokens")
        fresh = base + usage["cache_creation_input_tokens"] if base is not None else None
        row = {
            "arm": record["arm"], "pages": count, "trial": record["repetition"],
            "inputAll": fresh + usage["cache_read_input_tokens"] if fresh is not None else None,
            "inputFresh": fresh, "cacheRead": usage.get("cache_read_input_tokens"),
            "output": usage.get("output_tokens"), "thinking": record.get("thinkingTokens"),
            "turns": record.get("turns"), "modelWallSeconds": record["modelWallSeconds"],
            "treeEqual": False, "pdfEqual": False, "popplerPages": None, "allPageTextEqual": False,
            "pdfSha256": "", "error": record.get("generationError", ""),
        }
        rows.append(row)
        if row["error"]:
            continue
        try:
            answer = record["answer"]
            actual = materialize(row["arm"], answer, data, image)
            expected = reference(data)
            row["treeEqual"] = actual == expected
            pdf = render(actual, executable)
            row["pdfEqual"] = pdf == render(expected, executable)
            row["pdfSha256"] = hashlib.sha256(pdf).hexdigest()
            extracted = subprocess.run(["pdftotext", "-raw", "-", "-"], input=pdf, capture_output=True,
                                       check=True, timeout=30).stdout.decode()
            pages = extracted.rstrip("\n").split("\f")
            if pages[-1] == "":
                pages.pop()
            row["popplerPages"] = len(pages)
            row["allPageTextEqual"] = [page.strip() for page in pages] == [r["label"] for r in data["pages"]]
        except (ValueError, subprocess.SubprocessError) as error:
            # Output remains available for reproducing failures. Never copy arbitrary model text into logs.
            row["error"] = type(error).__name__ + (f": exit {error.returncode}" if isinstance(error, subprocess.CalledProcessError) else "")
    if not rows:
        raise ValueError("No recorded responses found")
    with (folder / "verified.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--image", default="node:24-bookworm-slim")
    cli.add_argument("--binary", type=Path, default=ROOT / "target/static/release/pressjet")
    options = cli.parse_args()
    rows = verify(options.folder, options.image, options.binary)
    print(f"{sum(r['pdfEqual'] and r['allPageTextEqual'] and r['treeEqual'] for r in rows)}/{len(rows)} first-pass matches")
