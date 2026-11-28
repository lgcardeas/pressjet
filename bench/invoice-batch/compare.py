"""Time equivalent Pressjet JSON and Gotenberg HTML exports with curl and Poppler."""

import argparse
from collections import Counter
import json
import os
import re
import statistics
import subprocess
from pathlib import Path


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("work", type=Path)
parser.add_argument("pages", type=int, choices=[20, 200])
parser.add_argument("--pressjet", default="http://127.0.0.1:18982")
parser.add_argument("--gotenberg", default="http://127.0.0.1:18983")
args = parser.parse_args()
work = args.work.resolve()
count = args.pages
json_body = Path(work, f"invoice-batch-{count}.json")
html_body = Path(work, f"invoice-batch-{count}.html")
auth = f"Authorization: Bearer {os.environ['PRESSJET_COMPARE_KEY']}"
paths = {
    "Pressjet JSON": [
        "-H",
        auth,
        "-H",
        "Content-Type: application/json",
        "--data-binary",
        f"@{json_body}",
        args.pressjet + "/v1/generate",
    ],
    "Gotenberg HTML": [
        "-F",
        f"files=@{html_body};filename=index.html",
        "-F",
        "preferCssPageSize=true",
        "-F",
        "printBackground=true",
        "-F",
        f"files=@{work / 'logo.png'}",
        args.gotenberg + "/forms/chromium/convert/html",
    ],
}
expected = json.loads((work / f"invoice-batch-expected-{count}.json").read_text())
results = {key: [] for key in paths}
reference = None
for i in range(8):
    names = list(paths)
    if i % 2:
        names.reverse()
    for name in names:
        pdf = Path(work, f"invoice-batch-{count}-{name.split()[0]}.pdf")
        result = subprocess.run(
            [
                "curl",
                "--fail-with-body",
                "-sS",
                "--max-time",
                "90",
                "-o",
                str(pdf),
                "-w",
                "%{time_total}",
                *paths[name],
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode:
            raise SystemExit(f"{name} request failed: {result.stderr.strip()}")
        ms = float(result.stdout) * 1000
        raw = subprocess.check_output(["pdftotext", "-layout", pdf, "-"], text=True)
        pages = raw.split("\f")[:-1]
        assert len(pages) == count, (name, len(pages))
        normalized = []
        for page_number, (page, invoice) in enumerate(
            zip(pages, expected, strict=True), 1
        ):
            words = " ".join(page.split())
            for key in (
                "number",
                "purchaseOrder",
                "customer",
                "customerStreet",
                "dueDate",
                "subtotal",
                "balance",
            ):
                assert invoice[key] in words, (name, page_number, key)
            assert f"{page_number} / {count}" in words, (name, page_number, "footer")
            rows = [
                " ".join(line.split())
                for line in page.splitlines()
                if re.match(r"^[A-Z]{2}-[0-9]{3}\s", line.strip())
            ]
            assert rows == [
                " ".join(
                    str(line[key])
                    for key in ("code", "description", "quantity", "rate", "amount")
                )
                for line in invoice["lines"]
            ], (name, page_number, rows)
            normalized.append(Counter(words.split()))
        if reference is None:
            reference = normalized
        assert normalized == reference, (
            name,
            "An invoice has different extracted words",
        )
        images = subprocess.check_output(["pdfimages", "-list", pdf], text=True)
        assert sorted(
            {int(line.split()[0]) for line in images.splitlines()[2:]}
        ) == list(range(1, count + 1)), name
        if i:
            results[name].append(ms)
        print(
            count,
            name,
            i,
            round(ms, 2),
            sum(len(invoice["lines"]) for invoice in expected),
            flush=True,
        )
(work / f"invoice-batch-compare-{count}.json").write_text(
    json.dumps(
        {
            k: {"samples_ms": v, "median_ms": statistics.median(v)}
            for k, v in results.items()
        },
        indent=2,
    )
)
print((work / f"invoice-batch-compare-{count}.json").read_text())
