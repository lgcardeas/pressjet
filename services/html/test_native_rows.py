"""Differential checks against the unmodified print engine in the deployed worker image."""

import json
import unittest
from unittest.mock import patch
from xml.etree.ElementTree import TreeBuilder, tostring

import worker
from compare import CSS_FOOTER
from native_rows import parse_dom, parse_print_html, render_rows
from print_html import document_tree, layout_html
from print_input import ProfileError
from weasyprint import HTML

from bench import gotenberg_html


def invoice(count):
    return gotenberg_html(count).replace("</head>", CSS_FOOTER + "</head>")


def layout(source, fast, **limits):
    doc, pages, assets, _ = layout_html(
        source.encode(),
        **{"byte_limit": 262144, "opener_limit": 4096, "node_limit": 20000, **limits},
        row_renderer=render_rows if fast else None,
        print_parser=parse_print_html if fast else None,
    )
    return document_tree(doc, pages, assets), bool(getattr(pages, "pressjet_fragments", {}))


class PrintRows(unittest.TestCase):
    def compare(self, source, native):
        expected, _ = layout(source, False)
        actual, used = layout(source, True)
        self.assertEqual(actual, expected)
        self.assertEqual(used, native)

    def test_document_and_page_edges(self):
        for count in (1, 8, 26, 27, 28, 29, 58, 59, 100, 500):
            with self.subTest(rows=count):
                self.compare(invoice(count), count >= 8)

    def test_changed_fonts_columns_and_data(self):
        source = invoice(101).replace("40pt", "48pt").replace("80pt", "87pt")
        source = source.replace(
            "freight, handling, inspection and delivery confirmation for a long-distance shipment",
            "delivery",
        )
        self.compare(
            source.replace("#e5e7eb", "#478abc")
            .replace("class=row", "class=shipment")
            .replace(".row", ".shipment"),
            True,
        )

    def test_features_that_need_full_layout(self):
        source = invoice(40)
        for variant in (
            source.replace("Item 0005:", "many words " * 30 + "end"),
            source.replace("Item ", "商品 "),
            source.replace(".row {", ".row:nth-child(odd) {"),
            source.replace("display: flex;", "display: block;"),
            source.replace(".d { flex: 1;", ".d { background: #aaeeee; flex: 1;"),
        ):
            with self.subTest():
                self.compare(variant, False)

    def test_decimal_padding_and_paper_sizes(self):
        source = invoice(100)
        for variant in (
            source.replace("6pt 0", "4.6pt 3px").replace("Letter", "A4"),
            source.replace("6pt 0", "2pt 1pt 4pt 0"),
        ):
            self.compare(variant, True)

    def test_spanish_and_mixed_script_rows(self):
        self.compare(invoice(40).replace("Item ", "Envío ").replace("$", "€"), True)
        self.compare(invoice(40).replace("Item 0005:", "商品 0005:"), True)

    def test_native_parser_keeps_text_attributes_and_tail(self):
        src = '<!doctype html><html><head><title>A &amp; B</title></head><body><div class="a" lang="es">\nA &lt; B<br> € &#233;\r\n</div></body></html>'
        actual = parse_dom(src, TreeBuilder())
        self.assertEqual(tostring(actual), tostring(HTML(string=src).etree_element))
        self.assertIsNone(parse_dom("<!doctype html><table><tr><td>X", TreeBuilder()))

    def test_original_limits_apply_before_and_after_grouping(self):
        with self.assertRaisesRegex(ProfileError, "node budget"):
            layout(invoice(40), True, node_limit=110)
        with self.assertRaisesRegex(ProfileError, "page budget"):
            layout(invoice(100), True, page_limit=1)
        for fast in (False, True):
            with self.assertRaisesRegex(ProfileError, "unsupported attribute"):
                layout(invoice(100).replace("class=row", 'class=row title="label"', 1), fast)

    def test_semantic_profile_keeps_its_writer(self):
        source = (
            '<html lang="en"><head><title>Invoice</title></head><body><p>Paid</p></body></html>'
        )
        req = json.dumps({"version": 1, "html": source, "profile": "pdf-ua-1"}).encode()
        with patch.object(worker, "render_rows", side_effect=AssertionError):
            code, pdf = worker.render(req, (200, 24000000, 20000, 64000000), set(), 262144)
        self.assertEqual(code, 4)
        self.assertTrue(pdf.startswith(b"%PDF-"))


if __name__ == "__main__":
    unittest.main()
