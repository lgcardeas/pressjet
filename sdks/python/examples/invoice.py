"""Renders a small invoice to invoice.pdf.

PRESSJET_URL=http://localhost:8080 PRESSJET_API_KEY=pj_sk_... python examples/invoice.py
"""

from pathlib import Path

import pressjet
from pressjet import document, page, page_number, text, view

LINES = [("Design work", 1200.00), ("Hosting", 49.00)]


def money(amount: float) -> str:
    return f"${amount:,.2f}"


def main() -> None:
    invoice = document(
        page(
            view(
                text("Invoice INV-001", style={"fontSize": 20, "fontWeight": "bold"}),
                text("Acme Corp.", style={"color": "#6b7280"}),
                fixed=True,
                style={"flexDirection": "row", "justifyContent": "space-between"},
            ),
            view(
                [
                    view(
                        text(name, style={"flex": 1}),
                        text(money(amount), style={"width": 80, "textAlign": "right"}),
                        style={"flexDirection": "row", "paddingVertical": 4},
                    )
                    for name, amount in LINES
                ],
                style={"marginTop": 24, "borderTopWidth": 1, "borderTopColor": "#e5e7eb"},
            ),
            text(
                "Total: ",
                text(money(sum(amount for _, amount in LINES)), style={"fontWeight": "bold"}),
                style={"marginTop": 12, "textAlign": "right"},
            ),
            page_number(style={"position": "absolute", "bottom": 20, "right": 40, "fontSize": 8}),
            size="A4",
            style={"padding": 40, "fontFamily": "Helvetica", "fontSize": 10},
        ),
        title="Invoice INV-001",
    )

    with pressjet.Client() as client:
        pdf = client.generate(invoice)
    Path("invoice.pdf").write_bytes(pdf)
    print(f"Wrote invoice.pdf ({len(pdf)} bytes)")


if __name__ == "__main__":
    main()
