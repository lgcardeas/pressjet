"""Check invoice rows and report the position of the total on each rendered first page."""
import re
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

ANVIL_ROWS = (
    "2 Blue large widgets $15.00 $30.00",
    "4 Green medium widgets $10.00 $40.00",
    "5 Red small widgets with logo $7.00 $35.00",
)
SPARKSUITE_ROWS = (
    "Website design $300.00", "Hosting (3 months) $75.00", "Domain name (1 year) $10.00",
)


def check(path, rows, total):
    text = subprocess.check_output(["pdftotext", "-layout", str(path), "-"], text=True)
    lines = [" ".join(line.split()) for line in text.splitlines()]
    monetary_lines = [line for line in lines if re.search(r"\$[0-9]", line)]
    if monetary_lines[:-1] != list(rows) or monetary_lines[-1].split()[-1:] != [total]:
        raise ValueError(f"{path.name}: unexpected items, amounts or total")
    xml = subprocess.check_output(["pdftotext", "-bbox", str(path), "-"])
    pages = ElementTree.fromstring(xml).findall(".//{*}page")
    if len(pages) != 1:
        raise ValueError(f"{path.name}: expected one page")
    words = [w for w in pages[0].iterfind(".//{*}word") if w.text == total]
    if len(words) != 1:
        raise ValueError(f"{path.name}: expected one total")
    right = float(words[0].get("xMax"))
    top = float(words[0].get("yMin"))
    print(f"{path.name}: items and total verified; total right edge {right:.1f} pt, top {top:.1f} pt")
    return right, top


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    check(directory / "sparksuite.pdf", SPARKSUITE_ROWS, "$385.00")
    reference = check(directory / "anvil.pdf", ANVIL_ROWS, "$105.00")
    adapted = check(directory / "items.pdf", ANVIL_ROWS, "$105.00")
    print(f"Adapted minus original Anvil total: horizontal {adapted[0]-reference[0]:+.1f} pt, "
          f"vertical {adapted[1]-reference[1]:+.1f} pt")
