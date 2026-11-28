from pathlib import Path
import unittest

from import_invoice import import_invoice, MAX_BYTES, MAX_MARKUP_OPENERS, ProfileError


class ImportTests(unittest.TestCase):
    def test_invoice(self):
        doc = import_invoice(Path(__file__).with_name("simple.html").read_bytes())
        self.assertEqual(doc["properties"]["title"], "Invoice PJ-001")
        blocks = doc["children"][0]["children"]
        self.assertEqual([block["children"][0] for block in blocks], [
            "Invoice PJ-001", "Billed to North & Pine", "Services",
            "Layout review — 2 × $45.00 = $90.00",
            "Proof copy — 1 × $10.00 = $10.00", "Total USD $100.00",
        ])
        self.assertEqual(blocks[-1]["properties"]["style"]["textAlign"], "right")

    def test_rejected_input(self):
        for fragment in [
            b"<script></script>", b"<img src='logo.png'>", b"<p hidden>total</p>",
            b"<p style='display:none'>total</p>", b"<p>A</p>lost",
            b"<table><tr><td>item</td></tr></table>", b"<p><span>item</span></p>",
            b"<link rel='stylesheet' href='style.css'>", b"<p>invalid \xff</p>",
        ]:
            with self.subTest(fragment=fragment), self.assertRaises(ProfileError):
                import_invoice(b"<!doctype html>" + fragment)

    def test_input_budgets(self):
        for source in (b"x" * (MAX_BYTES + 1), b"<p>" * (MAX_MARKUP_OPENERS + 1)):
            with self.assertRaisesRegex(ProfileError, "limit"):
                import_invoice(source)
