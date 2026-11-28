"""Compare native and HTML invoice requests against the deployment under test.

Run with services/html/check-deployment.sh IMAGE results.csv on a Linux cgroup v2 host.
Each row includes both containers' CPU and separately sampled resident charges.
"""

from collections import defaultdict
import csv
import json
import os
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
import time
from urllib.request import Request, urlopen

from bench import charge, gotenberg_html, pressjet_document
from cgroup_metrics import Sample, container_group


def measure(api_group, html_group, kind, rows):
    payload = {"version": 1}
    if kind == "html":
        payload["html"] = gotenberg_html(rows)
    else:
        payload["layout"] = pressjet_document(rows)
    request = Request(
        os.environ["PRESSJET_TEST_URL"] + "/v1/" + kind,
        json.dumps(payload).encode(),
        {
            "Authorization": "Bearer " + os.environ["PRESSJET_TEST_API_KEY"],
            "Content-Type": "application/json",
        },
    )
    with Sample(api_group) as api, Sample(html_group) as html:
        start = time.perf_counter()
        with urlopen(request, timeout=40) as response:
            pdf = response.read()
        latency = (time.perf_counter() - start) * 1000
    content = subprocess.check_output(
        ["pdftotext", "-layout", "-", "-"], input=pdf
    ).decode()
    assert re.findall(r"Item (\d{4}):", content) == [f"{i + 1:04}" for i in range(rows)]
    assert (
        charge(rows - 1)[1] in content
        and f"${sum(100 + i * 1.25 for i in range(rows)):,.2f}" in content
    )
    return [
        kind,
        rows,
        round(latency, 2),
        round(api.cpu_ms + html.cpu_ms, 2),
        round(api.peak / 2**20, 2),
        round(html.peak / 2**20, 2),
        len(pdf),
    ]


def plot(csv_path, image_path):
    import matplotlib.pyplot as plt
    from matplotlib.ticker import ScalarFormatter

    with open(csv_path, newline="") as source:
        data = defaultdict(list)
        for row in csv.DictReader(source):
            data[row["operation"], int(row["items"])].append(row)
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    for axis, (field, title, unit, log) in zip(
        axes.flat,
        [
            ("latency_ms", "HTTP latency", "ms · log scale", True),
            ("total_cpu_ms", "Combined CPU time", "ms · log scale", True),
            ("api_peak_mib", "Rust API memory", "MiB", False),
            ("html_peak_mib", "HTML worker memory", "MiB", False),
        ],
    ):
        for kind, name, color in [
            ("html", "HTML", "#00766c"),
            ("generate", "Native JSON", "#a64c14"),
        ]:
            y = [
                median(float(row[field]) for row in data[kind, n])
                for n in (1, 100, 500)
            ]
            axis.plot(range(3), y, marker="o", color=color, linewidth=2, label=name)
        axis.set_xticks(range(3), ["1", "100", "500"])
        axis.set_xlabel("Invoice items")
        axis.set_ylabel(unit)
        axis.set_title(title, loc="left", fontweight="bold")
        if log:
            axis.set_yscale("log")
            axis.yaxis.set_major_formatter(ScalarFormatter())
        else:
            axis.set_ylim(bottom=0)
        axis.grid(axis="y", alpha=0.25)
        axis.spines[["top", "right"]].set_visible(False)
    axes[0, 0].legend()
    fig.suptitle(
        "Pressjet invoice rendering · median of seven warm requests", fontsize=16
    )
    fig.savefig(image_path, dpi=145)
    plt.close(fig)


def main():
    if sys.argv[1] == "--plot":
        plot(sys.argv[2], sys.argv[3])
        return
    api, html = map(container_group, sys.argv[1:3])
    with Path(sys.argv[3]).open("w", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(
            [
                "round",
                "operation",
                "items",
                "latency_ms",
                "total_cpu_ms",
                "api_peak_mib",
                "html_peak_mib",
                "pdf_bytes",
            ]
        )
        for iteration in range(8):
            for rows in (1, 100, 500):
                pair = (
                    ["generate", "html"] if iteration % 2 == 0 else ["html", "generate"]
                )
                for kind in pair:
                    result = measure(api, html, kind, rows)
                    if iteration:
                        writer.writerow([iteration, *result])
                        output.flush()


if __name__ == "__main__":
    main()
