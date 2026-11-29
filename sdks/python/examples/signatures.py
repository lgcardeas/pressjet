"""Write a native signature page to stdout for the Pressjet CLI or HTTP client."""

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from pressjet import BlockNode, Style, ViewNode, document, image, page, text, view

SignatureStyle = Literal["line", "box", "square"]
FIELD_STYLES: dict[SignatureStyle, Style] = {
    "line": {"width": 240, "height": 52, "borderBottomWidth": 0.75},
    "box": {"width": 240, "height": 52, "borderWidth": 0.75},
    "square": {"width": 84, "height": 84, "borderWidth": 0.75},
}


def signature_field(name: str, appearance: SignatureStyle = "line") -> ViewNode:
    return view(
        view(style={**FIELD_STYLES[appearance], "borderColor": "#465361", "maxWidth": "100%"}),
        text(name, style={"fontSize": 11, "marginTop": 5}),
        wrap=False,
    )


def signature_section(fields: Sequence[ViewNode], heading: str = "Signatures") -> ViewNode:
    if not fields:
        return view()
    spacing: Style = {"gap": 14}
    first = view(
        text(heading, style={"fontSize": 16, "fontWeight": "bold"}),
        fields[0],
        keep_together=True,
    )
    rows = [first, *fields[1:]]
    # A long roster can span pages. Keep the last two names together when they fit.
    if len(rows) > 2:
        rows[-2:] = [view(*rows[-2:], keep_together=True, style=spacing)]
    return view(*rows, keep_together=True, style=spacing)


def draft_watermark(mode: Literal["none", "horizontal", "diagonal"]) -> BlockNode | None:
    if mode == "none":
        return None
    placement: Style = {"position": "absolute", "top": 288, "left": 96, "width": 420}
    if mode == "diagonal":
        stamp = Path(__file__).with_name("draft-diagonal.png").read_bytes()
        return image(stamp, fixed=True, style={**placement, "height": 216, "objectFit": "contain"})
    return text(
        "DRAFT",
        fixed=True,
        style={
            **placement,
            "top": 352,
            "textAlign": "center",
            "fontSize": 70,
            "fontWeight": "bold",
            "opacity": 0.1,
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", help="Signer names in document order")
    parser.add_argument("--style", choices=FIELD_STYLES, default="line")
    parser.add_argument("--watermark", choices=["none", "horizontal", "diagonal"], default="none")
    args = parser.parse_args()
    names = args.names or ["Alex Morgan", "Sam Rivera", "Jordan Lee"]
    layout = document(
        page(
            draft_watermark(args.watermark),
            signature_section([signature_field(name, args.style) for name in names]),
            size="LETTER",
            style={"padding": 54, "color": "#243240"},
        ),
        title="Signatures",
    )
    json.dump(layout, sys.stdout)


if __name__ == "__main__":
    main()
