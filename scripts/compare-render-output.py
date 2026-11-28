#!/usr/bin/env python3
"""Compare two pressjet binaries on the invoice fixture and all published benchmark sizes."""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bench.bench import page_count, pressjet_document

# Row counts for the published page sizes, measured with the original renderer.
BENCH_ROWS = {1: 1, 6: 152, 50: 1516, 100: 3066, 200: 6166, 500: 15468}


def render(binary: Path, document: Path) -> bytes:
    return subprocess.run(
        [binary, "render", document], check=True, stdout=subprocess.PIPE, timeout=120
    ).stdout


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        fixtures = [ROOT / "spec/fixtures/invoice.document.json"]
        for pages, rows in BENCH_ROWS.items():
            document = pressjet_document(rows)
            # The throughput benchmark varies the title to defeat caches. Freeze it for comparison.
            document["properties"]["title"] = f"Invoice benchmark {pages}"
            fixture = Path(directory) / f"bench-{pages}.json"
            fixture.write_text(json.dumps(document), encoding="utf-8")
            fixtures.append(fixture)
        for fixture in fixtures:
            before = render(args.before.resolve(), fixture)
            after = render(args.after.resolve(), fixture)
            if before != after:
                raise SystemExit(f"{fixture.name}: PDF bytes changed")
            print(f"{fixture.name}: {page_count(after)} pages, {hashlib.sha256(after).hexdigest()}")


if __name__ == "__main__":
    main()
