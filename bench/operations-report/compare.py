"""Time equivalent Pressjet JSON and Gotenberg HTML exports with curl and Poppler."""

import argparse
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
json_body = Path(work, f"pressjet-rich-{count}.json")
html_body = Path(work, f"pressjet-rich-{count}.html")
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
        *sum(
            [
                ["-F", f"files=@{work / (p + '.png')}"]
                for p in ("receiving", "inventory", "dispatch", "quality")
            ],
            [],
        ),
        args.gotenberg + "/forms/chromium/convert/html",
    ],
}
results = {key: [] for key in paths}
reference = None
for i in range(8):
    names = list(paths)
    if i % 2:
        names.reverse()
    for name in names:
        pdf = Path(work, f"pressjet-rich-{count}-{name.split()[0]}.pdf")
        out = subprocess.check_output(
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
            ]
        )
        ms = float(out) * 1000
        raw = subprocess.check_output(["pdftotext", "-layout", pdf, "-"], text=True)
        pages = raw.split("\f")[:-1]
        assert len(pages) == count, (name, len(pages))
        records = []
        for j, page in enumerate(pages, 1):
            assert (
                "Inbound receiving",
                "Inventory reconciliation",
                "Outbound dispatch",
                "Quality inspection",
            )[(j - 1) % 4] in page
            assert f"Page {j} of {count}" in " ".join(page.split()), (name, j)
            assert "Reconciliation table" in page and "FOLLOW-UP" in page
            rows = re.findall(r"OP-(\d{3}-\d{2})", page)
            assert rows == [f"{j:03d}-{k:02d}" for k in range(1, 9 + (j - 1) % 3)], (
                name,
                j,
            )
            records.extend(rows)
        normalized = " ".join(raw.split())
        if reference is None:
            reference = normalized
        assert normalized == reference, (name, "Text differs from the reference")
        images = subprocess.check_output(["pdfimages", "-list", pdf], text=True)
        assert sorted(
            {int(line.split()[0]) for line in images.splitlines()[2:]}
        ) == list(range(1, count + 1)), name
        if i:
            results[name].append(ms)
        print(count, name, i, round(ms, 2), len(records), flush=True)
(work / f"pressjet-rich-compare-{count}.json").write_text(
    json.dumps(
        {
            k: {"samples_ms": v, "median_ms": statistics.median(v)}
            for k, v in results.items()
        },
        indent=2,
    )
)
print((work / f"pressjet-rich-compare-{count}.json").read_text())
