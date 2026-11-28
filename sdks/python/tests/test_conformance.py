"""Builds spec/fixtures/invoice.document.json with the builders (docs/sdk-design.md)."""

import base64
import json
from typing import Any

from conftest import SPEC, load_fixture

from pressjet import DiagnosticCode, DocumentNode, document, image, page, page_number, text, view


def build_invoice(logo: bytes) -> DocumentNode:
    return document(
        page(
            view(
                image(logo, style={"width": 48, "height": 48}),
                text("Invoice", style={"fontSize": 20, "fontWeight": "bold"}),
                fixed=True,
                style={
                    "flexDirection": "row",
                    "justifyContent": "space-between",
                    "marginBottom": 24,
                },
            ),
            text("Billed to ", text("Acme Corp.", style={"fontWeight": "bold"})),
            view(
                view(
                    text("Design work", style={"flex": 1}),
                    text("$1,200.00", style={"width": 80, "textAlign": "right"}),
                    style={"flexDirection": "row"},
                ),
                wrap=False,
                style={
                    "borderTopWidth": 1,
                    "borderTopColor": "#e5e7eb",
                    "paddingTop": 8,
                    "marginTop": 16,
                },
            ),
            text("Terms and conditions", break_=True),
            page_number(
                "Page {pageNumber} of {totalPages}",
                style={"position": "absolute", "bottom": 20, "right": 40, "fontSize": 8},
            ),
            size="A4",
            style={"padding": 40, "fontFamily": "Helvetica", "fontSize": 10, "color": "#111827"},
        ),
        title="Invoice INV-001",
        author="Pressjet",
    )


def fixture_logo(fixture: Any) -> bytes:
    src = fixture["children"][0]["children"][0]["children"][0]["properties"]["src"]
    assert isinstance(src, str)
    return base64.b64decode(src, validate=True)


def test_invoice_matches_the_fixture_as_json() -> None:
    fixture = load_fixture("invoice.document.json")
    built = build_invoice(fixture_logo(fixture))
    assert json.loads(json.dumps(built)) == fixture


def test_bytes_are_encoded_as_standard_padded_base64() -> None:
    fixture = load_fixture("invoice.document.json")
    src = fixture["children"][0]["children"][0]["children"][0]["properties"]["src"]
    built = build_invoice(fixture_logo(fixture))
    header = built["children"][0]["children"][0]
    assert header["type"] == "view"
    logo = header["children"][0]
    assert logo["type"] == "image"
    assert logo["properties"]["src"] == src


def test_diagnostic_codes_match_the_check_schema() -> None:
    schema = json.loads((SPEC / "check.schema.json").read_text(encoding="utf-8"))
    codes = schema["$defs"]["diagnostic"]["properties"]["code"]["enum"]
    assert sorted(DiagnosticCode) == sorted(codes)
