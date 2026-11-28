"""Reconcile WeasyPrint 70's page-local table tags using the original HTML element identities."""

from collections import defaultdict

import pydyf
from weasyprint.formatting_structure.boxes import TableBox

from print_input import ProfileError


def finish_tables(document, pdf):
    def obj(reference):
        return pdf.objects[int(reference.split()[0])]

    root = obj(pdf.catalog["StructTreeRoot"])
    nums = obj(root["ParentTree"])["Nums"]
    parents = dict(zip(nums[::2], nums[1::2]))
    pages = {ref: index for index, ref in enumerate(pdf.page_references)}
    artifacts = defaultdict(set)
    originals = {}
    cells = {}
    group_rows = defaultdict(dict)
    order_footers = {}

    def detach(tag):
        obj(tag["P"])["K"].remove(tag.reference)

    def discard_paint(tag):
        for child in tag["K"]:
            if isinstance(child, int):
                page = pages[tag["Pg"]]
                artifacts[page].add(child)
                parents[page][child] = b"null"
            else:
                discard_paint(obj(child))

    def combine(element, tag, *, repeated=False):
        first = originals.setdefault((element, tag["S"]), tag)
        if first is tag:
            return
        detach(tag)
        if repeated:
            discard_paint(tag)
            return
        for child in tag["K"]:
            if isinstance(child, int):
                page = pages[tag["Pg"]]
                parents[page][child] = first.reference
                first["K"].append(
                    pydyf.Dictionary({"Type": "/MCR", "Pg": tag["Pg"], "MCID": child})
                )
            else:
                obj(child)["P"] = first.reference
                first["K"].append(child)
        tag["K"].clear()

    # Capture the original tag ancestry before changing parent references.
    fragments = []
    for page in document.pages:
        for table in page._page_box.descendants():
            if not isinstance(table, TableBox):
                continue
            table_tags = {}
            for group in table.children:
                for row in group.children:
                    rows = group_rows[group.element]
                    row_index = rows.setdefault(row.element, len(rows))
                    for cell in row.children:
                        cell_tag = getattr(cell, "mark", None)
                        if cell_tag is None:
                            raise ProfileError("unmapped accessible table cell")
                        row_tag = obj(cell_tag["P"])
                        group_tag = obj(row_tag["P"])
                        table_tag = obj(group_tag["P"])
                        if table_tag["S"] != "/Table" or row_tag["S"] != "/TR":
                            raise ProfileError("unsupported accessible table structure")
                        table_tags[table_tag.number] = (table.element, table_tag, False)
                        for element, tag in [
                            (group.element, group_tag),
                            (row.element, row_tag),
                        ]:
                            table_tags[tag.number] = (element, tag, False)
                        table_tags[cell_tag.number] = (
                            cell.element,
                            cell_tag,
                            group.is_header or group.is_footer,
                        )
                        cells.setdefault(
                            cell.element,
                            (table.element, group.element, row_index, cell, cell_tag),
                        )
            fragments.extend(table_tags.values())

    for element, tag, repeat in fragments:
        if element is None:
            raise ProfileError("accessible tables require explicit markup")
        combine(element, tag, repeated=repeat)
        if tag["S"] == "/Table":
            first = originals[element, "/Table"]
            order_footers[first.number] = first
    for table in order_footers.values():
        table["K"].sort(key=lambda ref: obj(ref)["S"] == "/TFoot")
    associate_headers(cells.values())

    # Empty alternative text marks an image as decorative in HTML.
    for tag in pdf.objects:
        if (
            isinstance(tag, pydyf.Dictionary)
            and tag.get("S") == "/Figure"
            and "Alt" not in tag
        ):
            if tag.reference in obj(tag["P"])["K"]:
                detach(tag)
                discard_paint(tag)

    for page_index, mcids in artifacts.items():
        page = obj(pdf.page_references[page_index])
        stream = obj(page["Contents"]).stream
        replaced = set()
        for index, token in enumerate(stream):
            if (
                isinstance(token, dict)
                and token.get("MCID") in mcids
                and stream[index + 1] == b"BDC"
            ):
                replaced.add(token["MCID"])
                stream[index - 1 : index + 2] = ["/Artifact", b"", b"BMC"]
        if replaced != mcids:
            raise ProfileError("unsupported accessibility content stream")


def associate_headers(cells):
    """Map the original grid, including header rows printed on an earlier page."""
    columns = defaultdict(list)
    rows = defaultdict(list)
    for table, group, index, cell, tag in cells:
        if tag["S"] != "/TH":
            continue
        scope = cell.element.get("scope", "col")
        if scope == "col":
            for col in range(cell.grid_x, cell.grid_x + cell.colspan):
                columns[table, col].append(tag["ID"])
        elif scope == "row":
            for row in range(index, index + cell.rowspan):
                rows[group, row].append(tag["ID"])
        else:
            raise ProfileError("unsupported table header scope")
        tag["A"]["Scope"] = "/Column" if scope == "col" else "/Row"

    for table, group, index, cell, tag in cells:
        if tag["S"] != "/TD":
            continue
        associations = {}
        for ids in [
            *(rows[group, row] for row in range(index, index + cell.rowspan)),
            *(
                columns[table, col]
                for col in range(cell.grid_x, cell.grid_x + cell.colspan)
            ),
        ]:
            if len(ids) > 64:
                raise ProfileError("table header association budget exceeded")
            associations.update((header.string, header) for header in ids)
        if not associations:
            raise ProfileError("each accessible data cell needs a table header")
        tag["A"]["Headers"] = pydyf.Array(associations.values())
