"""Writes the data files of the benchmark tasks. They are committed; run this only to change them.

    python3 bench/agents/tasks/make_data.py

Everything is derived from fixed lists and arithmetic, with no randomness, so the files are the
same on every machine.
"""

import csv
import hashlib
import json
import pathlib

TASKS = pathlib.Path(__file__).resolve().parent

PRODUCTS = [
    "Hydraulic hose assembly", "Brake caliper bracket", "Açaí-grade stainless clamp", "Wheel hub bearing kit",
    "Señalización reflective tape", "Air filter element", "Fuel injector seal set", "Über-duty tow strap",
    "LED marker lamp, amber", "Coolant expansion tank", "Crème-finish mirror cover", "Suspension bushing",
    "Trailer coupling pin", "Door seal, driver side", "Niño-size safety wedge", "Exhaust clamp, 4 inch",
    "Wiper blade, 24 inch", "Battery terminal, brass", "Cabin air filter", "Mud flap, heavy duty",
]
LONG_NOTE = (
    " Supplied with mounting hardware, torque sheet and a certificate of conformity;"
    " inspect on delivery and report damage within two working days."
)


def money(cents: int) -> str:
    return f"{cents // 100:,}.{cents % 100:02d}"


def invoice() -> None:
    items = []
    subtotal = 0

    for index in range(1, 141):
        quantity = index % 9 + 1
        unit = 475 + (index * 137) % 9800
        amount = quantity * unit
        description = PRODUCTS[index % len(PRODUCTS)]

        if index % 11 == 0:
            description += "." + LONG_NOTE

        subtotal += amount
        items.append({
            "line": index,
            "sku": f"HN-{10000 + index * 37}",
            "description": description,
            "quantity": quantity,
            "unitPrice": money(unit),
            "amount": money(amount),
        })

    tax = round(subtotal * 0.21)
    document = {
        "invoiceNumber": "INV-2026-004871",
        "issued": "2026-11-18",
        "due": "2026-12-18",
        "currency": "EUR",
        "seller": {
            "name": "Talleres Peñalver & Hijos, S.L.",
            "address": ["Calle de la Estación 14", "46980 Paterna, Valencia", "España"],
            "taxId": "ESB46123987",
        },
        "buyer": {
            "name": "Müller Fahrzeugtechnik GmbH",
            "address": ["Österreicher Straße 201", "80339 München", "Deutschland"],
            "taxId": "DE811907980",
        },
        "items": items,
        "subtotal": money(subtotal),
        "taxRate": "21%",
        "tax": money(tax),
        "total": money(subtotal + tax),
        "paymentNote": "Payment by bank transfer within 30 days. Late payments accrue interest at 8% per year.",
    }

    folder = TASKS / "invoice"
    (folder / "invoice.json").write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n")

    checks = {
        "pages": {"min": 3, "max": 12},
        "required_text": [
            document["invoiceNumber"], document["seller"]["name"], document["buyer"]["name"],
            "Österreicher Straße 201", "46980 Paterna, Valencia", document["subtotal"], document["tax"],
            document["total"], "certificate of conformity; inspect on delivery",
        ],
        "once_each": [item["sku"] for item in items],
        "each_page_text": ["Unit price", document["invoiceNumber"]],
        "page_numbers": "Page {page} of {total}",
        "same_page": [["Subtotal", "Tax (21%)", "Total due"]],
        "rows_not_split": {"starts": [item["sku"] for item in items if item["line"] % 11 == 0], "ends": "two working days."},
    }
    (folder / "checks.json").write_text(json.dumps(checks, indent=1, ensure_ascii=False) + "\n")


REGIONS = [
    ("Northeast", 412, 96.4, 38.2, 1840), ("Southeast", 389, 94.1, 41.7, 1725), ("Midwest", 530, 97.8, 35.9, 2210),
    ("Southwest", 298, 91.3, 44.0, 1390), ("Mountain", 176, 93.6, 47.5, 905), ("Pacific", 455, 95.2, 39.8, 2085),
    ("Gulf Coast", 241, 90.7, 42.6, 1180), ("Great Lakes", 367, 96.9, 36.4, 1650), ("Mid-Atlantic", 322, 94.8, 40.1, 1495),
    ("Plains", 148, 92.2, 49.3, 760), ("New England", 133, 97.1, 37.0, 705), ("Appalachia", 119, 89.9, 45.8, 590),
    ("Cascadia", 204, 95.9, 38.9, 985), ("Sun Belt", 276, 93.0, 43.2, 1320),
]


def report() -> None:
    folder = TASKS / "report"

    with (folder / "metrics.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)

        writer.writerow(["Region", "Loads delivered", "On-time rate (%)", "Avg. transit (h)", "Revenue (k$)"])
        writer.writerows(REGIONS)

    headings = [
        "1. Executive summary", "2. Network performance", "3. Regional results", "4. Cost and margin",
        "5. Risks", "6. Outlook for the next quarter",
    ]
    cells = [str(value) for row in REGIONS for value in row]
    checks = {
        "pages": {"min": 2, "max": 7},
        "required_text": [
            "Quarterly Operations Review", "Third quarter 2026", "3,770", "94.6%", "$18.8M", "41.2 h",
            "carriers accepted within the first ten minutes", "the Plains and Appalachia regions",
            "diesel averaged 4.6% above plan", "a second dispatcher shift in Denver",
        ] + sorted(set(cells)),
        "ordered": headings,
        "not_last_on_page": headings,
        "each_page_after_first_text": ["Quarterly Operations Review"],
        "page_numbers": "{page} / {total}",
        "same_line": [["Region", "Loads delivered", "Revenue (k$)"], ["Midwest", "530", "97.8", "35.9", "2210"]],
    }
    (folder / "checks.json").write_text(json.dumps(checks, indent=1, ensure_ascii=False) + "\n")


SPECS = [
    ("Measuring range", "−40 °C … +125 °C"), ("Accuracy", "±0.25 °C (0 °C … 70 °C)"),
    ("Resolution", "0.01 °C"), ("Supply voltage", "1.8 V … 5.5 V"), ("Standby current", "≤ 10 µA"),
    ("Pull-up resistor", "4.7 kΩ"), ("Response time τ₆₃", "≈ 1.2 s"), ("Sensing area", "2.5 mm × 2.5 mm = 6.25 mm²"),
    ("CO₂ cross-sensitivity", "< 0.1 % per 1000 ppm"), ("Thermal drift", "≤ 0.02 °C/year"),
    ("Interface", "I²C, 400 kHz → 1 MHz"), ("Housing", "IP67, ⌀ 12 mm"),
]
CONTACTS = [
    ("Ελένη Παπαδοπούλου", "Αθήνα, Ελλάδα", "Τεχνική υποστήριξη"),
    ("Дмитрий Соколов", "Алматы, Казахстан", "Техническая поддержка"),
    ("Zoë Müller-Łukasiewicz", "Kraków, Polska", "Wsparcie techniczne"),
    ("João Conceição", "São Paulo, Brasil", "Suporte técnico"),
    ("Şebnem Yıldırım", "İstanbul, Türkiye", "Teknik destek"),
    ("Søren Ærøskøbing", "Ærø, Danmark", "Teknisk support"),
]
PRICES = [("1 – 99", "€ 4.80", "£ 4.10", "¥ 790"), ("100 – 999", "€ 3.95", "£ 3.40", "¥ 650"), ("≥ 1000", "€ 3.10", "£ 2.65", "¥ 510")]


def datasheet() -> None:
    folder = TASKS / "datasheet"
    data = {
        "product": "TS-410 digital temperature sensor",
        "tagline": "Calibrated, low-power temperature sensing for cold-chain and industrial use",
        "revision": "Rev. C — November 2026",
        "specifications": [{"parameter": name, "value": value} for name, value in SPECS],
        "contacts": [{"name": name, "location": place, "role": role} for name, place, role in CONTACTS],
        "prices": [{"quantity": q, "eur": e, "gbp": g, "jpy": j} for q, e, g, j in PRICES],
        "note": "Values at 25 °C ± 2 °C unless noted. Accuracy is 3σ. “Typical” means the median of 500 units — not a guarantee.",
    }

    (folder / "datasheet.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")

    required = [data["product"], data["revision"], "“Typical” means the median of 500 units"]
    required += [value for _, value in SPECS] + ["Response time τ₆₃", "CO₂ cross-sensitivity"]
    required += [text for contact in CONTACTS for text in contact]
    required += [text for price in PRICES for text in price]
    checks = {
        "pages": {"min": 1, "max": 1},
        "required_text": required,
        "same_line": [["Standby current", "≤ 10 µA"], ["≥ 1000", "€ 3.10", "£ 2.65", "¥ 510"], ["Дмитрий Соколов", "Алматы, Казахстан"]],
        "text_is_text": True,
    }
    (folder / "checks.json").write_text(json.dumps(checks, indent=1, ensure_ascii=False) + "\n")


CLAUSES = [
    ("Definitions", "In this Agreement, “Services” means the transport coordination, dispatch and reporting services described in Schedule A; “Fees” means the amounts payable under clause 4; “Confidential Information” means all information disclosed by one party to the other that is marked confidential or that a reasonable person would understand to be confidential; and “Business Day” means a day other than a Saturday, Sunday or public holiday in the State of Delaware."),
    ("Term", "This Agreement begins on the Effective Date and continues for an initial term of twenty-four (24) months. It then renews for successive periods of twelve (12) months unless either party gives written notice of non-renewal at least ninety (90) days before the end of the current period."),
    ("Services", "The Provider shall perform the Services with reasonable skill and care, using personnel who are suitably qualified and experienced. The Provider shall meet the service levels set out in Schedule B and shall report on them monthly. The Client shall give the Provider the access, information and decisions it reasonably needs, and delays caused by the Client extend the Provider’s deadlines by the same number of days."),
    ("Fees and payment", "The Client shall pay the Fees set out in Schedule C. The Provider shall invoice monthly in arrears and the Client shall pay each undisputed invoice within thirty (30) days of receipt. Amounts not paid when due bear interest at eight percent (8%) per year from the due date until payment. The Fees are exclusive of sales, use and value-added taxes, which the Client shall pay in addition."),
    ("Changes", "Either party may request a change to the Services in writing. The Provider shall respond within ten (10) Business Days with the effect of the change on the Fees and the timetable. No change is binding until both parties have signed a change order."),
    ("Confidentiality", "Each party shall keep the other’s Confidential Information secret, use it only to perform this Agreement, and disclose it only to those of its employees and contractors who need it and are bound by obligations no less protective. These obligations continue for five (5) years after termination and do not apply to information that is public, independently developed or lawfully received from a third party."),
    ("Data protection", "Each party shall comply with the data protection laws that apply to it. Where the Provider processes personal data for the Client, it shall do so only on the Client’s documented instructions, apply appropriate technical and organisational measures, and notify the Client without undue delay, and in any event within seventy-two (72) hours, of a personal data breach."),
    ("Intellectual property", "Each party keeps the intellectual property it owned before the Effective Date. The Provider owns the tools and methods it uses to perform the Services. The Client owns the reports and data produced specifically for it, on payment of the Fees for them, and receives a non-exclusive licence to use the Provider’s tools to the extent needed to read those reports."),
    ("Warranties", "Each party warrants that it has the authority to enter into this Agreement. The Provider warrants that the Services will conform to Schedule A in all material respects. Except as stated in this Agreement, all warranties, conditions and terms implied by statute or common law are excluded to the fullest extent permitted by law."),
    ("Limitation of liability", "Neither party is liable for loss of profit, loss of business or indirect or consequential loss. Each party’s total liability under this Agreement in any twelve (12) month period is limited to the Fees paid or payable in that period. Nothing in this Agreement limits liability for death or personal injury caused by negligence, for fraud, or for any liability that cannot be limited by law."),
    ("Termination", "Either party may terminate this Agreement by written notice if the other commits a material breach and does not remedy it within thirty (30) days of being asked to, or becomes insolvent. On termination the Client shall pay for the Services performed up to the date of termination, and each party shall return or destroy the other’s Confidential Information."),
    ("Force majeure", "Neither party is in breach for a delay or failure caused by events beyond its reasonable control, including natural disasters, war, strikes other than of its own staff, and failures of public networks. The affected party shall tell the other promptly and resume performance as soon as it reasonably can. If the event lasts more than sixty (60) days, either party may terminate by written notice."),
    ("Notices", "Notices under this Agreement must be in writing and sent to the address of the other party given at the head of this Agreement, by courier or by email with confirmation of receipt. A notice is received on the next Business Day after it is sent."),
    ("General", "This Agreement is the whole agreement between the parties about its subject and replaces all earlier ones. It may be changed only in writing signed by both parties. Neither party may assign it without the other’s written consent, which shall not be unreasonably withheld. If a provision is found unenforceable, the rest remains in force. This Agreement is governed by the laws of the State of Delaware, and the courts of that State have exclusive jurisdiction."),
]


def contract() -> None:
    folder = TASKS / "contract"
    lines = [
        "# Master Services Agreement", "",
        "This Master Services Agreement (the “Agreement”) is made on 1 December 2026 (the “Effective Date”) between **Northline Freight Systems, Inc.**, a Delaware corporation with offices at 400 Harbor Street, Wilmington, DE 19801 (the “Provider”), and **Castellano & Reyes Logistics LLC**, a Texas limited liability company with offices at 2210 Commerce Avenue, Laredo, TX 78040 (the “Client”).", "",
    ]

    for number, (title, body) in enumerate(CLAUSES, start=1):
        lines += [f"## {number}. {title}", "", body, ""]
        # A second paragraph on every clause makes the document long enough to span several pages.
        lines += [f"{number}.1 The parties shall review the operation of this clause at each quarterly meeting and record any agreed interpretation in the minutes, which then form part of this Agreement.", ""]

    lines += [
        "## Signatures", "",
        "IN WITNESS WHEREOF the parties have signed this Agreement on the Effective Date.", "",
        "| For the Provider | For the Client |", "| --- | --- |",
        "| Northline Freight Systems, Inc. | Castellano & Reyes Logistics LLC |",
        "| Name: Margaret O’Donnell | Name: Rodrigo Castellano Ibáñez |",
        "| Title: Chief Operating Officer | Title: Managing Member |",
        "| Date: ____________________ | Date: ____________________ |",
        "| Signature: ____________________ | Signature: ____________________ |", "",
    ]
    (folder / "agreement.md").write_text("\n".join(lines))

    headings = [f"{number}. {title}" for number, (title, _) in enumerate(CLAUSES, start=1)]
    checks = {
        "pages": {"min": 2, "max": 9},
        "required_text": [
            "Master Services Agreement", "Northline Freight Systems, Inc.", "Castellano & Reyes Logistics LLC",
            "within seventy-two (72) hours, of a personal data breach", "eight percent (8%) per year",
            "strikes other than of its own staff", "the courts of that State have exclusive jurisdiction",
            "14.1 The parties shall review the operation of this clause", "Rodrigo Castellano Ibáñez", "Margaret O’Donnell",
        ],
        "ordered": headings,
        "not_last_on_page": headings,
        "each_page_text": ["Master Services Agreement — Confidential"],
        "page_numbers": "Page {page} of {total}",
        "same_page": [["IN WITNESS WHEREOF", "Margaret O’Donnell", "Rodrigo Castellano Ibáñez", "Chief Operating Officer", "Managing Member"]],
        "same_line": [["Margaret O’Donnell", "Rodrigo Castellano Ibáñez"]],
    }
    (folder / "checks.json").write_text(json.dumps(checks, indent=1, ensure_ascii=False) + "\n")


def dispatch(count: int) -> None:
    folder = TASKS / f"dispatch-{count}"
    folder.mkdir(exist_ok=True)
    labels = ["Dispatch " + hashlib.sha256(f"pressjet-test/{i}".encode()).hexdigest()[:12]
              for i in range(count)]
    data = {"pages": [{"label": label} for label in labels]}
    checks = {"pages": {"min": count, "max": count}, "page_labels": labels,
              "a4_portrait": True, "pdf_title": "Dispatch slips"}
    (folder / "labels.json").write_text(json.dumps(data, indent=2) + "\n")
    (folder / "checks.json").write_text(json.dumps(checks, indent=2) + "\n")


if __name__ == "__main__":
    for name in ("invoice", "report", "datasheet", "contract"):
        (TASKS / name).mkdir(exist_ok=True)

    invoice()
    report()
    datasheet()
    contract()
    for count in (1, 200):
        dispatch(count)
