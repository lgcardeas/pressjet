"""Compare local PDF renderers on equal invoice row counts (Linux Docker and Poppler)."""

import argparse
import csv
import http.client
import json
import os
import re
import socket
import statistics
import subprocess
import time
from contextlib import nullcontext
from pathlib import Path

from bench import gotenberg_html, multipart, request_for
from cgroup_metrics import Sample, container_group

# The adapters and servers run on the same private Docker bridge.
SERVICES = {
    "pressjet": ("pj-bench-native", 8080),
    "gotenberg": ("pj-bench-chrome", 3000),
    "browserless": ("pj-bench-browserless", 3000),
    "weasyprint": ("pj-bench-weasy", 8080),
    "react-pdf": ("pj-bench-react", 8080),
}
CSS_FOOTER = """<style>@page { @bottom-left {
  content: "Page " counter(page) " of " counter(pages);
  font: 7pt Helvetica, Arial, sans-serif; color: #6b7280;
} }</style>"""


def render(engine, host, port, rows, resource_sample=None, html_source=None):
    if engine in ("weasyprint", "gotenberg", "browserless", "pressjet-html", "pressjet-html-reference"):
        html = html_source or gotenberg_html(rows).replace("</head>", CSS_FOOTER + "</head>")
        if engine in ("pressjet-html", "pressjet-html-reference"):
            path = "/v1/html"
            body = json.dumps({"version": 1, "html": html}).encode()
            headers = {"Content-Type": "application/json", "Authorization": f"Bearer {os.environ['PRESSJET_API_KEY']}"}
        elif engine == "gotenberg":
            path = "/forms/chromium/convert/html"
            body, content_type = multipart(
                {"index.html": html}, {"preferCssPageSize": "true", "printBackground": "true"}
            )
            headers = {"Content-Type": content_type}
        elif engine == "browserless":
            path = "/pdf?token=local-benchmark-only"
            body = json.dumps({"html": html, "options": {"preferCSSPageSize": True, "printBackground": True}}).encode()
            headers = {"Content-Type": "application/json"}
        else:
            path = "/render"
            body = html.encode()
            headers = {"Content-Type": "text/html; charset=utf-8"}
    else:
        path, body, headers = request_for(engine, rows, os.environ["PRESSJET_API_KEY"])
        if engine == "react-pdf":
            path, headers = "/render", {"Content-Type": "application/json"}
    conn = http.client.HTTPConnection(host, port, timeout=120)
    try:
        with resource_sample if resource_sample is not None else nullcontext():
            start = time.perf_counter_ns()
            conn.request("POST", path, body, headers)
            response = conn.getresponse()
            pdf = response.read()
            ms = (time.perf_counter_ns() - start) / 1e6
        if response.status != 200 or not pdf.startswith(b"%PDF-"):
            raise ValueError(f"{engine} returned HTTP {response.status} without a usable PDF")
        return pdf, round(ms, 2)
    finally:
        conn.close()


def validate(pdf, rows):
    text = subprocess.check_output(["pdftotext", "-layout", "-", "-"], input=pdf).decode()
    pages = text.rstrip("\f").split("\f")
    items = re.findall(r"Item (\d+):", text)
    if items != [f"{i:04d}" for i in range(1, rows + 1)]:
        raise ValueError("missing, duplicated or unordered invoice items")
    amounts = re.findall(r"\$[\d,]+\.\d{2}", text)
    values = [100 + i * 1.25 for i in range(rows)]
    if amounts != [f"${v:,.2f}" for v in [*values, sum(values)]]:
        raise ValueError("incorrect amounts or invoice total")
    return len(pages), all(f"Page {i} of {len(pages)}" in page for i, page in enumerate(pages, 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", nargs="+", type=int, default=[1, 100, 500])
    parser.add_argument("--samples", type=int, default=7)
    parser.add_argument("--save-examples", type=Path)
    parser.add_argument("--resource-csv", type=Path, help="Record per-request Linux cgroup v2 metrics")
    parser.add_argument("--both-inputs", action="store_true", help="Also measure the public HTML endpoint and its isolated worker")
    parser.add_argument("--html-reference", action="store_true", help="Include a second HTML deployment with native row layout disabled")
    args = parser.parse_args()
    if args.html_reference and not args.both_inputs:
        parser.error("--html-reference requires --both-inputs")
    if args.samples < 1 or min(args.rows) < 1:
        parser.error("samples and row counts must be positive")
    if args.save_examples:
        args.save_examples.mkdir(parents=True, exist_ok=True)
    hosts = {}
    groups = {}
    records = []
    services = dict(SERVICES)
    if args.both_inputs:
        services["pressjet-html"] = ("pj-bench-html-api", 8080)
    if args.html_reference:
        services["pressjet-html-reference"] = ("pj-bench-html-reference-api", 8080)
    for name, (container, port) in services.items():
        host = subprocess.check_output(
            ["docker", "inspect", "-f", '{{(index .NetworkSettings.Networks "pj-invoice-bench").IPAddress}}', container],
            text=True,
        ).strip()
        deadline = time.monotonic() + 60
        while True:
            try:
                with socket.create_connection((host, port), timeout=2):
                    break
            except OSError:
                if time.monotonic() >= deadline:
                    raise RuntimeError(f"{name} did not start") from None
                time.sleep(0.5)
        hosts[name] = (host, port)
        if args.resource_csv:
            groups[name] = [container_group(container)]
            if name == "pressjet-html":
                groups[name].append(container_group("pj-bench-html-worker"))
            if name == "pressjet-html-reference":
                groups[name].append(container_group("pj-bench-html-reference-worker"))
    for rows in args.rows:
        samples = {name: [] for name in hosts}
        sizes = {name: [] for name in hosts}
        quality = {}
        for iteration in range(args.samples + 1):
            html_source = None
            reference_pair = {}
            if args.html_reference:
                html_source = gotenberg_html(rows).replace("</head>", CSS_FOOTER + "</head>")
            names = list(hosts)
            offset = iteration % len(names)
            for name in names[offset:] + names[:offset]:
                sample = Sample(*groups[name]) if args.resource_csv and iteration else None
                pdf, ms = render(name, *hosts[name], rows, sample, html_source)
                if args.html_reference and name in ("pressjet-html", "pressjet-html-reference"):
                    reference_pair[name] = pdf
                pages, footer = validate(pdf, rows)
                if iteration == 0:
                    quality[name] = (pages, footer)
                    if args.save_examples:
                        (args.save_examples / f"{name}-{rows}.pdf").write_bytes(pdf)
                else:
                    if (pages, footer) != quality[name]:
                        raise ValueError(f"inconsistent pagination for {name}")
                    samples[name].append(ms)
                    sizes[name].append(len(pdf))
                    if sample is not None:
                        records.append({
                            "engine": name, "rows": rows, "round": iteration, "pages": pages,
                            "page_footers": footer, "pdf_bytes": len(pdf), "latency_ms": ms,
                            **sample.metrics(),
                        })
            if args.html_reference and reference_pair["pressjet-html"] != reference_pair["pressjet-html-reference"]:
                raise ValueError(f"HTML PDF bytes differ at {rows} rows in round {iteration}")
        for name, values in samples.items():
            pages, footer = quality[name]
            report = {
                "engine": name, "rows": rows, "pages": pages, "page_footers": footer,
                "median_pdf_kib": round(statistics.median(sizes[name]) / 1024, 1),
                "samples_ms": values, "median_ms": round(statistics.median(values), 2),
            }
            print(json.dumps(report), flush=True)

    if args.resource_csv:
        with args.resource_csv.open("w", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=records[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)


if __name__ == "__main__":
    main()
