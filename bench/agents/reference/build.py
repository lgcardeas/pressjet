"""Reference solutions: one Pressjet document per task, to show that every task can be met and
that the checks pass on a correct file. Agents never see this folder.

    python3 bench/agents/reference/build.py <task> <task folder> <out.json>
"""

import csv
import json
import pathlib
import re
import sys


def node(type, style=None, *children, **properties):
    if style:
        properties["style"] = style

    return {"type": type, "properties": properties, "children": list(children)}


def text(value, **style):
    return node("text", style or None, str(value))


def cell(value, width, align="left", **style):
    size = {"width": width} if width else {"flex": 1}

    return node("text", {"textAlign": align, **size, **style}, str(value))


def table(columns, rows, **row_properties):
    line = {"flexDirection": "row", "gap": 8, "paddingVertical": 3, "borderBottomWidth": 0.5, "borderBottomColor": "#dddddd"}
    header = node("view", {**line, "backgroundColor": "#f2f2f2", "paddingHorizontal": 4},
                  *[cell(name, width, align, fontWeight="bold") for name, width, align in columns], fixed=True)
    body = [node("view", {**line, "paddingHorizontal": 4},
                 *[cell(value, width, align) for value, (_, width, align) in zip(row, columns)], **row_properties)
            for row in rows]

    return node("view", None, header, *body)


def footer(template, left=None):
    style = {"position": "absolute", "bottom": 22, "left": 40, "right": 40, "fontSize": 8, "color": "#666666"}

    if left is None:
        return node("text", {**style, "textAlign": "center"}, fixed=True, pageNumberText=template)

    return node("view", {**style, "flexDirection": "row", "justifyContent": "space-between"},
                text(left), node("text", None, pageNumberText=template), fixed=True)


def spans(markdown):
    """A paragraph with **bold** runs as the children of a text node."""
    parts = re.split(r"\*\*(.+?)\*\*", markdown)

    return [part if index % 2 == 0 else text(part, fontWeight="bold") for index, part in enumerate(parts) if part]


def invoice(folder):
    data = json.loads((folder / "invoice.json").read_text())

    def party(title, who):
        return node("view", {"flex": 1}, text(title, fontSize=8, color="#666666"), text(who["name"], fontWeight="bold"),
                    *[text(line) for line in who["address"]], text(f"Tax id: {who['taxId']}"))

    columns = [("#", 22, "right"), ("SKU", 58, "left"), ("Description", None, "left"), ("Qty", 28, "right"),
               ("Unit price", 58, "right"), ("Amount", 62, "right")]
    rows = [[item["line"], item["sku"], item["description"], item["quantity"], item["unitPrice"], item["amount"]] for item in data["items"]]

    def total(label, amount, **style):
        return node("view", {"flexDirection": "row", "justifyContent": "flex-end", "gap": 16},
                    cell(label, 90, "right", **style), cell(f"€ {amount}", 80, "right", **style))

    totals = node("view", {"marginTop": 10, "gap": 3}, total("Subtotal", data["subtotal"]), total(f"Tax ({data['taxRate']})", data["tax"]),
                  total("Total due", data["total"], fontWeight="bold"), wrap=False)
    head = node("view", {"flexDirection": "row", "justifyContent": "space-between", "marginBottom": 14},
                text("Invoice", fontSize=24, fontWeight="bold"),
                node("view", {"alignItems": "flex-end"}, text(data["invoiceNumber"], fontWeight="bold"),
                     text(f"Issued {data['issued']}"), text(f"Due {data['due']}")))
    page = node("page", {"padding": 40, "paddingBottom": 48, "fontSize": 9}, head,
                node("view", {"flexDirection": "row", "gap": 24, "marginBottom": 16}, party("From", data["seller"]), party("Bill to", data["buyer"])),
                table(columns, rows, wrap=False), totals, text(data["paymentNote"], marginTop=14, color="#444444"),
                footer("Page {pageNumber} of {totalPages}", data["invoiceNumber"]), size="A4")

    return node("document", None, page, title=f"Invoice {data['invoiceNumber']}")


def sections(markdown):
    """Splits markdown into (heading, paragraphs) by its `## ` lines."""
    found = []

    for block in re.split(r"\n(?=## )", markdown):
        lines = block.strip().split("\n")
        found.append((lines[0].lstrip("# ").strip(), [line for line in lines[1:] if line.strip()]))

    return found


def report(folder):
    parts = sections((folder / "report.md").read_text())
    intro = parts[0][1]
    title = parts[0][0]
    figures = [line[2:].split(" — ") for line in parts[1][1]]
    rows = list(csv.reader((folder / "metrics.csv").open()))
    columns = [(rows[0][0], None, "left")] + [(name, 92, "right") for name in rows[0][1:]]
    cards = node("view", {"flexDirection": "row", "gap": 10, "marginTop": 14, "marginBottom": 8},
                 *[node("view", {"flex": 1, "padding": 10, "backgroundColor": "#f2f4f7", "borderRadius": 6},
                        text(value, fontSize=20, fontWeight="bold"), text(label, fontSize=8, color="#555555")) for value, label in figures])
    body = []

    for heading, paragraphs in parts[2:]:
        blocks = []

        for paragraph in paragraphs:
            if paragraph.startswith("["):
                blocks.append(node("view", {"marginTop": 4, "marginBottom": 10}, table(columns, rows[1:], wrap=False)))
            else:
                blocks.append(text(paragraph, marginBottom=8, fontSize=10, lineHeight=1.45))

        opening = node("view", None, text(heading, fontSize=14, fontWeight="bold", marginTop=10, marginBottom=6), blocks[0], wrap=False)
        body += [opening, *blocks[1:]]

    header = node("text", {"position": "absolute", "top": 22, "left": 48, "right": 48, "fontSize": 8, "color": "#666666"}, title, fixed=True)
    first = node("page", {"padding": 48, "paddingBottom": 54, "fontSize": 10},
                 text(title, fontSize=26, fontWeight="bold"), text(intro[0].split(": ", 1)[1], fontSize=13, color="#333333"),
                 text(intro[1].split(": ", 1)[1], fontSize=9, color="#666666", marginTop=4), cards, *body,
                 footer("{pageNumber} / {totalPages}"), size="LETTER")

    # The header belongs to every page but the first: it is drawn over a white band there.
    cover = node("view", {"position": "absolute", "top": 0, "left": 0, "right": 0, "height": 44, "backgroundColor": "#ffffff"})
    first["children"] = [header, cover] + first["children"]

    return node("document", None, first, title=title)


def datasheet(folder):
    data = json.loads((folder / "datasheet.json").read_text())

    def section(title, columns, rows):
        return node("view", {"marginTop": 12}, text(title, fontSize=11, fontWeight="bold", marginBottom=4), table(columns, rows))

    page = node("page", {"padding": 40, "fontSize": 9},
                text(data["product"], fontSize=20, fontWeight="bold"), text(data["tagline"], color="#444444"),
                text(data["revision"], fontSize=8, color="#666666", marginTop=2),
                section("Specifications", [("Parameter", 180, "left"), ("Value", None, "left")],
                        [[spec["parameter"], spec["value"]] for spec in data["specifications"]]),
                section("Technical contacts", [("Name", 170, "left"), ("Location", 150, "left"), ("Role", None, "left")],
                        [[contact["name"], contact["location"], contact["role"]] for contact in data["contacts"]]),
                section("Price per unit", [("Quantity", None, "left"), ("EUR", 90, "right"), ("GBP", 90, "right"), ("JPY", 90, "right")],
                        [[price["quantity"], price["eur"], price["gbp"], price["jpy"]] for price in data["prices"]]),
                text(data["note"], fontSize=7.5, color="#555555", marginTop=14), size="A4")

    return node("document", None, page, title=data["product"])


def contract(folder):
    parts = sections((folder / "agreement.md").read_text())
    title, opening = parts[0]
    body = [node("text", {"fontSize": 16, "fontWeight": "bold", "textAlign": "center", "marginBottom": 14}, title),
            node("text", {"textAlign": "justify", "marginBottom": 8, "fontSize": 10, "lineHeight": 1.35}, *spans(opening[0]))]

    for heading, paragraphs in parts[1:-1]:
        first, *rest = [node("text", {"textAlign": "justify", "marginBottom": 8, "fontSize": 10, "lineHeight": 1.35}, *spans(p)) for p in paragraphs]
        body.append(node("view", None, text(heading, fontWeight="bold", marginTop=6, marginBottom=4), first, wrap=False))
        body += rest

    witness, *rows = parts[-1][1]
    cells = [[value.strip() for value in row.strip("|").split("|")] for row in rows if "---" not in row]
    column = lambda index: node("view", {"flex": 1, "gap": 6}, *[text(row[index], fontWeight="bold" if n < 2 else "normal") for n, row in enumerate(cells)])
    body.append(node("view", {"marginTop": 12}, text(witness, marginBottom=12),
                     node("view", {"flexDirection": "row", "gap": 30}, column(0), column(1)), wrap=False))

    header = node("text", {"position": "absolute", "top": 26, "left": 60, "right": 60, "fontSize": 8, "color": "#666666", "textAlign": "right"},
                  "Master Services Agreement — Confidential", fixed=True)
    page = node("page", {"padding": 60, "paddingTop": 56, "paddingBottom": 56, "fontSize": 10, "fontFamily": "Times-Roman"},
                header, *body, footer("Page {pageNumber} of {totalPages}"), size="LETTER")

    return node("document", None, page, title=title)


if __name__ == "__main__":
    task, folder, out = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
    document = {"invoice": invoice, "report": report, "datasheet": datasheet, "contract": contract}[task](folder)

    pathlib.Path(out).write_text(json.dumps(document, ensure_ascii=False))
