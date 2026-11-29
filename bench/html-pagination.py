"""Compare seeded HTML page-break cases using the native CLI and the benchmark reference services."""

import argparse
import json
import random
import re
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from compare import render


MARKER = re.compile(r"QA-[0-9]{4}")


def nested_case(rng, kind, sections):
    parts = []
    for section in range(sections):
        marker = f"QA-{section:04d}"
        rule = rng.choice(("break-after: page", "page-break-after: always"))
        paragraph = f"<p>{marker}</p>"
        boundary = f'<p style="{rule}">{marker}</p>'
        empty = f'<div style="{rule}"></div>'
        content = {
            "nested-after": boundary,
            "nested-empty-after": paragraph + empty,
            "nested-hidden": boundary + '<p style="display: none">hidden</p>',
            "nested-absolute": boundary + f'<aside style="position: absolute; top: 0">STAMP-{section:04d}</aside>',
            "nested-inline": boundary + "<span>final inline text</span>",
            "nested-final": boundary if section == sections - 1 else paragraph,
        }[kind]
        for _ in range(rng.randint(1, 4)):
            tag = rng.choice(("section", "article", "div"))
            padding = rng.randint(0, 4)
            content = f'<{tag} style="padding: {padding}pt">\n{content}\n</{tag}>'
        parts.append(content)
    return parts


def make_cases(seed, count, suite):
    rng = random.Random(seed)
    for index in range(count):
        if suite == "nested":
            sections = rng.randint(2, 4)
            kind = (
                "nested-after", "nested-empty-after", "nested-hidden",
                "nested-absolute", "nested-inline", "nested-final",
            )[index % 6]
            parts = nested_case(rng, kind, sections)
        else:
            kind, parts, sections = sibling_case(rng, index)
        content = "\n".join(parts)
        if rng.choice((True, False)):
            content = f"<article>{content}</article>"
        margin = rng.randint(12, 28)
        font_size = rng.randint(9, 15)
        html = (
            "<!doctype html><html><head><meta charset='utf-8'>"
            f"<style>@page {{ size: A4; margin: {margin}mm; }}"
            f"body {{ margin: 0; font: {font_size}pt sans-serif; }}"
            "p { margin: 0 0 3pt; }</style></head>"
            f"<body>{content}</body></html>"
        )
        yield f"{index:03d}-{kind}", html, sections


def sibling_case(rng, index):
    kind = (
        "empty-after", "empty-before", "inline-after", "nonempty-after",
        "hidden", "positioned", "trailing", "consecutive",
    )[index % 8]
    sections = rng.randint(2, 4)
    parts = []
    for section in range(sections):
        if section:
            css = rng.choice(("break-after: page", "page-break-after: always"))
            if kind == "empty-before":
                css = rng.choice(("break-before: page", "page-break-before: always"))
            if kind in ("hidden", "positioned"):
                css += "; " + ("display: none" if kind == "hidden" else "position: absolute")
            if kind != "nonempty-after":
                tag = rng.choice(("div", "section"))
                separator = f'<{tag} style="{css}"> \n </{tag}>'
                parts.append(separator)
                if kind == "consecutive":
                    parts.append(separator)
        marker = f"QA-{section:04d}"
        if kind == "inline-after":
            parts.append(f"<span>{marker}</span>")
        elif kind == "nonempty-after" and section + 1 < sections:
            parts.append(f'<p style="break-after: page">{marker}</p>')
        else:
            parts.append(f"<p>{marker}</p>")
    if kind == "trailing":
        parts.append('<div style="break-after: page"></div>')
    return kind, parts, sections


def inspect_pdf(pdf, sections):
    text = subprocess.check_output(["pdftotext", "-layout", "-", "-"], input=pdf).decode()
    pages = text.removesuffix("\f").split("\f")
    markers = [MARKER.findall(page) for page in pages]
    if [marker for page in markers for marker in page] != [f"QA-{i:04d}" for i in range(sections)]:
        raise ValueError("missing, duplicated, or reordered text markers")
    return {
        "marker_pages": markers,
        "positioned_markers": [sorted(re.findall(r"STAMP-[0-9]{4}", page)) for page in pages],
        "page_text": [" ".join(page.split()) for page in pages],
    }


def pagination(result):
    if "marker_pages" in result:
        return result["marker_pages"], result["positioned_markers"]
    return None


def compare_case(path, html, sections, renderers):
    path.mkdir(exist_ok=True)
    source = path / "input.html"
    source.write_text(html, encoding="utf-8")
    outcomes = {}
    for name, renderer in renderers.items():
        try:
            pdf = renderer(source)
            (path / f"{name}.pdf").write_bytes(pdf)
            outcomes[name] = inspect_pdf(pdf, sections)
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            outcomes[name] = {"error": str(error)}
    first, second = (pagination(outcomes[name]) for name in ("chromium", "weasyprint"))
    for name in ("baseline", "pressjet"):
        if name in outcomes:
            observed = pagination(outcomes[name])
            outcomes[name]["matches_chromium"] = first is not None and observed == first
            outcomes[name]["matches_weasyprint"] = second is not None and observed == second
    return outcomes


def native(binary, source):
    result = subprocess.run(
        [str(binary.resolve()), "render", str(source)], capture_output=True, timeout=30,
    )
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace").strip())
    return result.stdout


def reference(name, origin, source):
    return render(name, origin.hostname, origin.port, 0, html_source=source.read_text(encoding="utf-8"))[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pressjet", required=True, type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--chromium", required=True, help="Origin of the Gotenberg benchmark service")
    parser.add_argument("--weasyprint", required=True, help="Origin of the WeasyPrint benchmark adapter")
    parser.add_argument("--seed", type=int, default=48127)
    parser.add_argument("--suite", choices=("siblings", "nested"), default="siblings")
    parser.add_argument("--cases", type=int, default=24)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--check", action="store_true", help="Require Pressjet to match where the references agree")
    parser.add_argument("--check-chromium", action="store_true", help="Require Pressjet to match Chromium on all cases")
    args = parser.parse_args()
    if args.cases < 1:
        parser.error("--cases must be positive")
    args.output.mkdir(parents=True, exist_ok=True)
    renderers = {
        "chromium": lambda source: reference("gotenberg", urlsplit(args.chromium), source),
        "weasyprint": lambda source: reference("weasyprint", urlsplit(args.weasyprint), source),
        "pressjet": lambda source: native(args.pressjet, source),
    }
    if args.baseline:
        renderers["baseline"] = lambda source: native(args.baseline, source)

    cases = {}
    summary = Counter(references_agree=0, reference_errors=0)
    for engine in ("pressjet", "baseline"):
        if engine in renderers:
            for reference_name in ("chromium", "weasyprint"):
                summary[f"{engine}_matches_{reference_name}"] = 0
            summary[f"{engine}_matches_agreed_cases"] = 0
    for name, html, sections in make_cases(args.seed, args.cases, args.suite):
        cases[name] = outcomes = compare_case(args.output / name, html, sections, renderers)
        chromium = pagination(outcomes["chromium"])
        weasyprint = pagination(outcomes["weasyprint"])
        if chromium is None or weasyprint is None:
            summary["reference_errors"] += 1
        elif chromium == weasyprint:
            summary["references_agree"] += 1
        for engine in ("pressjet", "baseline"):
            if engine in outcomes:
                for reference_name in ("chromium", "weasyprint"):
                    summary[f"{engine}_matches_{reference_name}"] += outcomes[engine][f"matches_{reference_name}"]
                if chromium is not None and chromium == weasyprint:
                    summary[f"{engine}_matches_agreed_cases"] += outcomes[engine]["matches_chromium"]
    result = {
        "suite": args.suite, "seed": args.seed, "case_count": args.cases,
        "summary": summary, "cases": cases,
    }
    (args.output / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], indent=2))
    if summary["reference_errors"]:
        parser.exit(1, "A reference renderer failed; see results.json.\n")
    if args.check and (
        not summary["references_agree"]
        or summary["pressjet_matches_agreed_cases"] != summary["references_agree"]
    ):
        parser.exit(1, "Pressjet did not match the reference consensus; see results.json.\n")
    if args.check_chromium and summary["pressjet_matches_chromium"] != args.cases:
        parser.exit(1, "Pressjet differed from Chromium; see results.json.\n")


if __name__ == "__main__":
    main()
