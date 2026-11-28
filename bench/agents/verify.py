"""Checks a PDF an agent produced against the checks of its task.

    python3 bench/agents/verify.py tasks/invoice/checks.json out.pdf

The checks read the PDF with poppler only (`pdfinfo`, `pdftotext`). Nothing here uses Pressjet, so
the benchmark is not judged by one of its contestants. Each check is a statement about the file
that is true or false; none is an opinion about how the page looks.

| Check | True when |
| --- | --- |
| `readable` | poppler opens the file and it has at least one page |
| `pages` | the page count is inside the task's range |
| `required_text` | every listed string is in the extracted text (whitespace ignored) |
| `once_each` | every listed string is in the text exactly once |
| `ordered` | the listed strings appear in this order |
| `each_page_text` | every page contains every listed string |
| `each_page_after_first_text` | every page but the first contains every listed string |
| `page_numbers` | page N of M contains the pattern filled in with N and M |
| `same_page` | for each group, one page contains all its strings |
| `same_line` | for each group, one text line contains all its strings, in order |
| `not_last_on_page` | no listed heading is the last body line of a page that is not the last |
| `rows_not_split` | each page has as many row endings as row beginnings among the listed rows |
| `inside_page` | no word touches or passes an edge of its page (a word cut off at the edge does) |
| `no_overlap` | no two words on a page are printed on top of each other |
"""

import json
import pathlib
import re
import subprocess
import sys
import unicodedata

LIGATURES = {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl"}
# poppler cuts a word at the page edge and drops what lies beyond, so a word that was cut off
# shows as a box that ends on the edge. No text is legitimately set this close to it.
EDGE_MARGIN = 1.0
# Two words overlap when their boxes, with the leading trimmed off, share this much of the smaller.
OVERLAP_SHARE = 0.4
LEADING_TRIM = 0.25
WORD = re.compile(r'<word xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)">(.*?)</word>')
PAGE = re.compile(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', re.S)


def run(*command: str) -> str:
    return subprocess.run(command, capture_output=True, text=True, timeout=120, check=True).stdout


def clean(text: str) -> str:
    """The same text however the PDF writer encoded it: composed, without ligatures or soft hyphens."""
    text = unicodedata.normalize("NFC", text)

    for ligature, letters in LIGATURES.items():
        text = text.replace(ligature, letters)

    return text.replace("­", "").replace(" ", " ")


def squeeze(text: str) -> str:
    """Text without any whitespace. poppler rebuilds spaces from the gaps between glyphs and can
    drop a narrow one (`1 / 3` reads as `1/3`), so no check depends on where the spaces are."""
    return "".join(clean(text).split())


def page_texts(pdf: str, count: int) -> list[str]:
    return [clean(run("pdftotext", "-layout", "-f", str(n), "-l", str(n), pdf, "-")) for n in range(1, count + 1)]


def word_boxes(pdf: str) -> list[tuple[float, float, list[tuple[float, float, float, float, str]]]]:
    pages = []

    for width, height, body in PAGE.findall(run("pdftotext", "-bbox", pdf, "-")):
        words = [(float(a), float(b), float(c), float(d), text) for a, b, c, d, text in WORD.findall(body)]
        pages.append((float(width), float(height), words))

    return pages


def overlapping(words: list[tuple[float, float, float, float, str]]) -> str | None:
    boxes = []

    for left, top, right, bottom, text in words:
        trim = (bottom - top) * LEADING_TRIM
        boxes.append((left, top + trim, right, bottom - trim, text))

    boxes.sort()

    for index, (left, top, right, bottom, text) in enumerate(boxes):
        area = (right - left) * (bottom - top)

        for other_left, other_top, other_right, other_bottom, other in boxes[index + 1:]:
            if other_left >= right:
                break

            shared_width = min(right, other_right) - other_left
            shared_height = min(bottom, other_bottom) - max(top, other_top)

            if shared_width <= 0 or shared_height <= 0:
                continue

            smaller = min(area, (other_right - other_left) * (other_bottom - other_top))

            if smaller > 0 and shared_width * shared_height >= OVERLAP_SHARE * smaller:
                return f"“{text}” and “{other}”"

    return None


def body_lines(text: str, furniture: list[str]) -> list[str]:
    """The lines of a page without its header and footer."""
    lines = [squeeze(line) for line in text.splitlines()]

    return [line for line in lines if line and not any(item and item in line for item in furniture)]


def verify(checks: dict, pdf: str) -> dict:
    results: list[dict] = []

    def record(name: str, passed: bool, detail: str = "") -> None:
        results.append({"check": name, "pass": bool(passed), "detail": "" if passed else detail[:300]})

    try:
        info = run("pdfinfo", pdf)
        count = int(re.search(r"^Pages:\s+(\d+)", info, re.M).group(1))
        pages = page_texts(pdf, count)
        boxes = word_boxes(pdf)
        record("readable", count > 0, "no pages")
    except Exception as error:  # A file poppler cannot read fails every check.
        record("readable", False, f"{type(error).__name__}: {error}")
        count, pages, boxes, info = 0, [], [], ""

    squeezed = [squeeze(page) for page in pages]
    whole = "".join(squeezed)
    total = len(pages)

    if "pages" in checks:
        bounds = checks["pages"]
        record("pages", bounds["min"] <= total <= bounds["max"], f"{total} pages, expected {bounds['min']} to {bounds['max']}")

    if "page_labels" in checks:
        record("page_labels", [page.strip() for page in pages] == checks["page_labels"],
               "per-page text differs from the labels in source order")

    if checks.get("a4_portrait"):
        record("a4_portrait", len(boxes) == total > 0 and all(
            abs(w - 595.28) <= 1 and abs(h - 841.89) <= 1 for w, h, _ in boxes
        ), "page dimensions differ from A4 portrait")

    if "pdf_title" in checks:
        title = re.search(r"^Title:\s*(.*?)$", info, re.M)
        record("pdf_title", title is not None and title.group(1) == checks["pdf_title"], "PDF title differs")

    if "required_text" in checks:
        missing = [text for text in checks["required_text"] if squeeze(text) not in whole]
        record("required_text", total > 0 and not missing, f"{len(missing)} missing, first: {missing[:3]}")

    if "once_each" in checks:
        wrong = [text for text in checks["once_each"] if whole.count(squeeze(text)) != 1]
        record("once_each", total > 0 and not wrong, f"{len(wrong)} not exactly once, first: {wrong[:3]}")

    if "ordered" in checks:
        position, out_of_order = 0, []

        for text in checks["ordered"]:
            found = whole.find(squeeze(text), position)

            if found < 0:
                out_of_order.append(text)
            else:
                position = found + 1

        record("ordered", total > 0 and not out_of_order, f"missing or out of order: {out_of_order[:3]}")

    def on_pages(name: str, texts: list[str], selected: list[int]) -> None:
        absent = [(number + 1, text) for number in selected for text in texts if squeeze(text) not in squeezed[number]]
        record(name, total > 0 and not absent, f"absent (page, text): {absent[:3]}")

    if "each_page_text" in checks:
        on_pages("each_page_text", checks["each_page_text"], list(range(total)))

    if "each_page_after_first_text" in checks:
        on_pages("each_page_after_first_text", checks["each_page_after_first_text"], list(range(1, total)))

    if "page_numbers" in checks:
        pattern = checks["page_numbers"]
        absent = [n + 1 for n in range(total) if squeeze(pattern.format(page=n + 1, total=total)) not in squeezed[n]]
        record("page_numbers", total > 0 and not absent, f"pages without “{pattern}”: {absent[:5]}")

    if "same_page" in checks:
        apart = [group for group in checks["same_page"] if not any(all(squeeze(text) in page for text in group) for page in squeezed)]
        record("same_page", total > 0 and not apart, f"not on one page: {apart[:1]}")

    if "same_line" in checks:
        lines = [squeeze(line) for page in pages for line in page.splitlines()]

        def in_order(line: str, group: list[str]) -> bool:
            position = 0

            for text in group:
                position = line.find(squeeze(text), position)

                if position < 0:
                    return False

                position += len(squeeze(text))

            return True

        apart = [group for group in checks["same_line"] if not any(in_order(line, group) for line in lines)]
        record("same_line", total > 0 and not apart, f"not on one line: {apart[:1]}")

    if "not_last_on_page" in checks:
        furniture = list(checks.get("each_page_text", [])) + list(checks.get("each_page_after_first_text", []))
        stranded = []

        for number, page in enumerate(pages[:-1], start=1):
            numbering = checks.get("page_numbers", "").format(page=number, total=total)
            lines = body_lines(page, [squeeze(text) for text in furniture + [numbering]])

            if lines and any(lines[-1] == squeeze(heading) for heading in checks["not_last_on_page"]):
                stranded.append((number, lines[-1]))

        record("not_last_on_page", total > 0 and not stranded, f"heading ends a page: {stranded[:3]}")

    if "rows_not_split" in checks:
        rows = checks["rows_not_split"]
        ending = squeeze(rows["ends"])
        split = [n + 1 for n, page in enumerate(squeezed) if sum(squeeze(start) in page for start in rows["starts"]) != page.count(ending)]
        record("rows_not_split", total > 0 and not split, f"a row is split on pages: {split[:5]}")

    outside, overlaps = [], []

    for number, (width, height, words) in enumerate(boxes, start=1):
        for left, top, right, bottom, text in words:
            if left < EDGE_MARGIN or top < EDGE_MARGIN or right > width - EDGE_MARGIN or bottom > height - EDGE_MARGIN:
                outside.append((number, text))

        pair = overlapping(words)

        if pair:
            overlaps.append((number, pair))

    record("inside_page", total > 0 and not outside, f"words cut off at the page edge (page, word): {outside[:3]}")
    record("no_overlap", total > 0 and not overlaps, f"words printed on top of each other: {overlaps[:2]}")

    passed = sum(result["pass"] for result in results)

    return {"ok": passed == len(results), "passed": passed, "total": len(results), "pages": total, "checks": results}


def main() -> int:
    checks_path, pdf = sys.argv[1], sys.argv[2]
    result = verify(json.loads(pathlib.Path(checks_path).read_text()), pdf)

    print(json.dumps(result, indent=1, ensure_ascii=False))

    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
