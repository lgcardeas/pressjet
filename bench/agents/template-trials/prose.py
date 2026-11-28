"""Author fresh prose in independent batches, then compare native section fragments with body slots."""
import argparse
import concurrent.futures
import csv
import gzip
import json
import re
import subprocess
from pathlib import Path

from trials import ROOT, query
from verify import materialize, render

# Every fact is synthetic. Identifiers, count strings and locations can be checked exactly.
FACTS = [
    ("North intake", "GL-812", "23 crates", "Harbor Four"),
    ("West intake", "RN-375", "41 crates", "Maple Bay"),
    ("South intake", "WP-206", "17 crates", "Cedar Gate"),
    ("East intake", "JB-593", "32 crates", "Elm Dock"),
]
TITLE = "Intake report"
SHARED = (
    "Write one original, factual paragraph per row, in order, about today's arrival of that shipment. "
    "Write two English sentences (20 to 45 words total per paragraph), including its exact shipment ID, "
    "count and location. Each paragraph must be understandable on its own. Include only supplied facts. "
    "A row is [section heading, shipment ID, count, location].\n"
)
INSTRUCTIONS = {
    "native-fragments": (
        "Return a JSON array of Pressjet native section nodes, one per row. Each section is a view with "
        "properties {} and two text-node children. For the heading use properties "
        '{"style":{"fontSize":15,"fontWeight":"bold","marginTop":8}} and the supplied heading as its '
        'only child. For the paragraph use properties {"style":{"marginTop":4}} and the new paragraph '
        'as its only child. Every node has keys type, properties and children. '
    ),
    "body-slots": "Return a JSON array of paragraph strings, one per row. The app supplies headings and layout. ",
}


def make_prompt(arm, batch):
    return SHARED + INSTRUCTIONS[arm] + json.dumps(FACTS[2 * batch: 2 * batch + 2], separators=(",", ":"))


def generate(out, model):
    cli_version = subprocess.check_output(["claude", "--version"], text=True).strip()
    cells = [(arm, batch, rep) for rep in [1, 2] for batch in [0, 1]
             for arm in (list(INSTRUCTIONS) if (batch + rep) % 2 else reversed(INSTRUCTIONS))]

    def call(cell):
        arm, batch, rep = cell
        result = query(make_prompt(arm, batch), model, 90, cli_version)
        result.update(arm=arm, batch=batch, repetition=rep)
        return result

    with gzip.open(out / "prose.jsonl.gz", "xt", encoding="utf-8") as stream:
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            for record in pool.map(call, cells):
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")
                stream.flush()


def assess(out, image, executable):
    with gzip.open(out / "prose.jsonl.gz", "rt") as stream:
        records = [json.loads(line) for line in stream]
    template = (ROOT / "sdks/typescript/templates/section-report.json").read_text()
    rows = []
    for rep in [1, 2]:
        for arm in INSTRUCTIONS:
            entries = sorted((r for r in records if r["repetition"] == rep and r["arm"] == arm),
                             key=lambda r: r["batch"])
            row = {"arm": arm, "trial": rep, "inputAll": 0, "cacheRead": 0, "output": 0, "thinking": 0,
                   "sumModelSeconds": 0, "physicalPages": 0, "valid": False, "error": ""}
            rows.append(row)
            try:
                parts = []
                for entry in entries:
                    u = entry["usage"]
                    row["inputAll"] += u["cache_creation_input_tokens"] + u["cache_read_input_tokens"] + u["input_tokens"]
                    row["cacheRead"] += u["cache_read_input_tokens"]
                    row["output"] += u["output_tokens"]
                    row["thinking"] += entry["thinkingTokens"]
                    row["sumModelSeconds"] += entry["modelWallSeconds"]
                    batch = json.loads(entry["answer"])
                    if not isinstance(batch, list) or len(batch) != 2:
                        raise ValueError("Unexpected batch size")
                    parts.extend(batch)
                texts = parts if arm == "body-slots" else [v["children"][1]["children"][0] for v in parts]
                sections = [{"heading": fact[0], "paragraphs": [{"body": body}]} for fact, body in zip(FACTS, texts, strict=True)]
                data = {"title": TITLE, "sections": sections}
                doc = materialize("template", template, data, image)
                if arm == "native-fragments" and doc["children"][0]["children"][1:] != parts:
                    raise ValueError("Native section layout differs")
                pdf = render(doc, executable)
                extracted = subprocess.run(["pdftotext", "-raw", "-", "-"], input=pdf, capture_output=True,
                                           check=True, timeout=30).stdout.decode()
                row["physicalPages"] = extracted.count("\f")
                expected = " ".join([TITLE, *(part for s in sections for part in [s["heading"], s["paragraphs"][0]["body"]])])
                if " ".join(extracted.split()) != " ".join(expected.split()):
                    raise ValueError("PDF text/order differs")
                for fact, body in zip(FACTS, texts, strict=True):
                    if not all(value in body for value in fact[1:]):
                        raise ValueError("Missing literal required fact")
                    if any(other[1] in body for other in FACTS if other != fact):
                        raise ValueError("Identifier on incorrect section")
                    if not 20 <= len(body.split()) <= 45 or len(re.findall(r"[.!?](?:\s|$)", body)) != 2:
                        raise ValueError("Prose sentence or word count")
                row["valid"] = True
            except (IndexError, KeyError, TypeError, ValueError, subprocess.SubprocessError) as error:
                row["error"] = str(error)[:140]
            row["sumModelSeconds"] = round(row["sumModelSeconds"], 3)
    with (out / "prose-verified.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{sum(r['valid'] for r in rows)}/{len(rows)} reports passed first attempt")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--generate", action="store_true", help="Run fresh online model calls before verification")
    cli.add_argument("--model", default="claude-sonnet-5-5")
    cli.add_argument("--image", default="node:24-bookworm-slim")
    cli.add_argument("--binary", type=Path, default=ROOT / "target/static/release/pressjet")
    args = cli.parse_args()
    if args.generate:
        args.folder.mkdir(parents=True, exist_ok=True)
        generate(args.folder, args.model)
    assess(args.folder, args.image, args.binary)
