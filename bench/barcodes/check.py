"""Renders barcodes and verification stamps, then reads them back with an independent decoder.

    python3 bench/barcodes/check.py <pressjet binary>

Needs poppler's pdftoppm and the zxing-cpp and Pillow Python packages. The pages are rasterized
by poppler, not by Pressjet, so the check covers the PDF a reader opens. It fails when a symbol
does not decode to the value it was given, when a stamp is missing from a page or names the wrong
page, when `pressjet verify` refuses a genuine code, or when it accepts a code against a changed
document.
"""

import argparse
import json
import pathlib
import re
import subprocess
import sys
import tempfile

import zxingcpp
from PIL import Image

INLINE = {
    "qr": "https://verify.example/lease/OH-2026-0417",
    "pdf417": "PRESSJET|OH-2026-0417|1847 Larkspur Ct|Nora Whitfield",
    "datamatrix": "OH-2026-0417",
    "code128": "OH-2026-0417",
}
STAMPS = {
    "qr": "bottom-right",
    "pdf417": "bottom-center",
    "datamatrix": "left-edge",
}
CLAUSE = (
    "The Tenant shall pay the Rent in full on or before the first day of each month without "
    "demand or deduction, at the address the Landlord names in writing. "
)


def format_name(name):
    return re.sub(r"[^a-z0-9]", "", name.lower()).replace("qrcode", "qr")


def document(stamp_format, position, clause=CLAUSE):
    barcodes = [
        {
            "type": "barcode",
            "properties": {"format": name, "value": value, "style": style},
            "children": [],
        }
        for (name, value), style in zip(
            INLINE.items(),
            [{"width": 90}, {"width": 200, "height": 60}, {"width": 60}, {"width": 160, "height": 40}],
        )
    ]
    paragraphs = [
        {"type": "text", "properties": {"style": {"marginBottom": 8}}, "children": [clause * 4]}
        for _ in range(20)
    ]

    return {
        "version": 1,
        "layout": {
            "type": "document",
            "properties": {
                "title": "Lease",
                "verification": {
                    "id": "OH-2026-0417",
                    "url": "https://verify.example/check",
                    "format": stamp_format,
                    "position": position,
                },
            },
            "children": [
                {
                    "type": "page",
                    "properties": {"size": "LETTER", "style": {"padding": 54, "fontSize": 10}},
                    "children": [
                        {
                            "type": "view",
                            "properties": {
                                "style": {"flexDirection": "row", "gap": 24, "alignItems": "flex-end", "marginBottom": 20}
                            },
                            "children": barcodes,
                        },
                        *paragraphs,
                    ],
                }
            ],
        },
    }


def new_key(binary):
    printed = subprocess.run([binary, "keys", "verification"], capture_output=True, text=True, check=True).stdout
    seed, public = [line.strip() for line in printed.splitlines() if line.startswith("  ")]

    return seed, public


def verify(binary, code, public, source):
    ran = subprocess.run(
        [binary, "verify", code, "--key", public, "--document", str(source)], capture_output=True, text=True
    )

    return ran.returncode, json.loads(ran.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("binary")
    arguments = parser.parse_args()
    binary = arguments.binary
    seed, public = new_key(binary)
    environment = {"PRESSJET_VERIFICATION_KEY": seed, "PATH": "/usr/bin:/bin"}
    failures = []

    with tempfile.TemporaryDirectory() as folder:
        out = pathlib.Path(folder)

        for stamp_format, position in STAMPS.items():
            source = out / f"{stamp_format}.json"
            pdf = out / f"{stamp_format}.pdf"
            source.write_text(json.dumps(document(stamp_format, position)))
            subprocess.run([binary, "render", str(source), "-o", str(pdf), "--quiet"], env=environment, check=True)
            subprocess.run(["pdftoppm", "-r", "300", "-png", str(pdf), str(out / stamp_format)], check=True)
            images = sorted(out.glob(f"{stamp_format}-*.png"))

            pages = len(images)

            if pages < 2:
                failures.append(f"{stamp_format} stamp: {pages} page, the check needs several")

            for number, image in enumerate(images, start=1):
                found = [(format_name(code.format.name), code.text) for code in zxingcpp.read_barcodes(Image.open(image))]
                stamps = [text for name, text in found if name == stamp_format and "id=OH-2026-0417" in text]

                if number == 1:
                    for name, value in INLINE.items():
                        if (name, value) not in found:
                            failures.append(f"{stamp_format} document: the inline {name} did not decode to its value")

                if len(stamps) != 1:
                    failures.append(f"{stamp_format} stamp, page {number}: {len(stamps)} stamps decoded")
                    continue

                code = stamps[0]

                if f"p={number}/{pages}" not in code:
                    failures.append(f"{stamp_format} stamp, page {number}: wrong page in {code}")

                status, answer = verify(binary, code, public, source)

                if status != 0 or answer.get("signature") != "valid" or answer.get("documentMatches") is not True:
                    failures.append(f"{stamp_format} stamp, page {number}: genuine code refused: {answer}")

                changed = out / f"{stamp_format}.changed.json"
                changed.write_text(json.dumps(document(stamp_format, position, CLAUSE.replace("first", "fifth"))))
                status, answer = verify(binary, code, public, changed)

                if status == 0 or answer.get("documentMatches") is not False:
                    failures.append(f"{stamp_format} stamp, page {number}: accepted against a changed document")

            print(f"{stamp_format} stamp at {position}: {pages} pages read")

    for failure in failures:
        print(f"FAIL {failure}", file=sys.stderr)

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
