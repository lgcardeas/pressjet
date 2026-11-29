"""Summarize the per-request CSV and plot latency, CPU time, utilization and RAM."""

import argparse
import csv
import math
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm, Normalize


NAMES = {
    "pressjet": "Pressjet JSON", "pressjet-html": "Pressjet HTML", "gotenberg": "Gotenberg", "browserless": "Browserless",
    "pressjet-html-reference": "Pressjet HTML (reference)",
    "weasyprint": "WeasyPrint", "react-pdf": "react-pdf", "dompdf": "dompdf", "jspdf": "jsPDF",
}


def summarize(path):
    with path.open(newline="") as source:
        groups = {}
        for row in csv.DictReader(source):
            key = row["engine"], int(row["rows"])
            groups.setdefault(key, []).append(row)
    summary = []
    for (engine, size), rows in groups.items():
        def middle(field):
            return round(median(float(row[field]) for row in rows), 2)

        summary.append({
            "engine": engine, "rows": size, "samples": len(rows),
            "p95_latency_ms": sorted(float(r["latency_ms"]) for r in rows)[math.ceil(.95 * len(rows)) - 1],
            "median_latency_ms": middle("latency_ms"), "median_cpu_ms": middle("cpu_ms"),
            "median_cpu_pct_one_core": middle("cpu_pct_one_core"),
            "median_ram_before_mib": middle("ram_before_mib"),
            "median_peak_sampled_mib": middle("ram_peak_sampled_mib"),
            "max_peak_sampled_mib": max(float(row["ram_peak_sampled_mib"]) for row in rows),
            "median_pdf_kib": round(middle("pdf_bytes") / 1024, 2),
        })
    return summary


def plot(summary, target):
    lookup = {(r["engine"], r["rows"]): r for r in summary}
    sizes = sorted({r["rows"] for r in summary})
    engines = [name for name in NAMES if (name, sizes[0]) in lookup]
    panels = [
        ("median_latency_ms", "HTTP latency · ms", "Blues", True),
        ("median_cpu_ms", "CPU time per PDF · ms", "Purples", True),
        ("median_cpu_pct_one_core", "CPU usage · % of one core", "Greens", False),
        ("median_peak_sampled_mib", "Peak container RAM · MiB", "Oranges", False),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(11.8, 6.8))
    for ax, (field, title, palette, logarithmic) in zip(axes.flat, panels):
        data = [[lookup[name, size][field] for size in sizes] for name in engines]
        top = max(max(row) for row in data)
        norm = LogNorm(min(min(row) for row in data), top) if logarithmic else Normalize(0, top)
        cmap = plt.get_cmap(palette)
        ax.imshow(data, cmap=cmap, norm=norm, aspect="auto")
        ax.set_title(title, loc="left", fontweight="bold", fontsize=12, pad=8)
        ax.set_xticks(range(len(sizes)), [f"{size:,} rows" if size != 1 else "1 row" for size in sizes])
        ax.set_yticks(range(len(engines)), [NAMES[name] for name in engines])
        ax.tick_params(length=0, pad=5)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for i, row in enumerate(data):
            for j, value in enumerate(row):
                red, green, blue, _ = cmap(norm(value))
                dark = 0.21 * red + 0.72 * green + 0.07 * blue < 0.53
                ax.text(j, i, f"{value:,.1f}", ha="center", va="center",
                        color="white" if dark else "#152027", fontsize=11)
    has_reference = "pressjet-html-reference" in engines
    fig.subplots_adjust(left=.18 if has_reference else .13, right=.99, top=.85,
                        bottom=.10, wspace=.62 if has_reference else .33, hspace=.50)
    fig.suptitle("Invoice rendering under a 1 CPU / 1 GiB limit", x=.015, y=.98,
                 ha="left", fontsize=19, fontweight="bold")
    fig.text(.015, .91, "Warm sequential requests  |  Cell values are medians across measured requests.", fontsize=11)
    fig.text(.015, .025, "Darker = higher within each panel. RAM includes child processes and charged cache; sampling interval 5 ms.", fontsize=9)
    fig.savefig(target, dpi=165, facecolor="white")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("samples", type=Path)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--chart", type=Path, required=True)
    args = parser.parse_args()
    summary = summarize(args.samples)
    with args.summary.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=summary[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary)
    plot(summary, args.chart)


if __name__ == "__main__":
    main()
