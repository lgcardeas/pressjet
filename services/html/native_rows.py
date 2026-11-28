"""Lay out independent flex rows in batches after HTML, CSS and asset validation."""

import math
import re
from contextlib import contextmanager
from itertools import groupby
from types import SimpleNamespace
from xml.etree.ElementTree import Element, TreeBuilder

import tinycss2
from cssselect2 import ElementWrapper
from pressjet_html_layout import RowLayout, interior_runs, parse_dom, row_frames
from print_html import paint_box, pt
from weasyprint import HTML
from weasyprint.formatting_structure import boxes
from weasyprint.text.ffi import FROM_UNITS, pango
from weasyprint.text.fonts import FontConfiguration
from weasyprint.text.line_break import Layout, line_size

# Removing a sibling must never change the cascade of another element. CSS outside
# this grammar, including structural selectors and running content, uses full layout.
PROPERTIES = frozenset(
    [
        "color",
        "background",
        "background-color",
        "width",
        "font",
        "font-size",
        "font-family",
        "font-weight",
        "text-align",
        "letter-spacing",
        "display",
        "flex",
        "flex-direction",
        "justify-content",
        "align-items",
        "padding",
        "padding-left",
        "padding-right",
        "padding-top",
        "padding-bottom",
        "margin",
        "margin-left",
        "margin-right",
        "margin-top",
        "margin-bottom",
        "border",
        "border-bottom",
        "break-inside",
    ]
)
SPACE = " \t\n\r\f"
PRINT_LINE = re.compile(r"[ -~¡-ÿĀ-ſ€–—…]+")


def parse_print_html(source, base_url, assets):
    if len(source) < 8192:
        return None
    root = parse_dom(source.decode("utf-8"), TreeBuilder())
    if root is None:
        return None
    # The parser admits no base elements. Keep the private resolver and print media.
    doc = HTML.__new__(HTML)
    doc.base_url = base_url
    doc.url_fetcher = assets
    doc.media_type = "print"
    doc.wrapper_element = ElementWrapper.from_html_root(root)
    doc.etree_element = root
    return doc


def simple_declarations(tokens):
    return all(
        d.type == "declaration" and d.lower_name in PROPERTIES and not d.important
        for d in tinycss2.parse_declaration_list(tokens, skip_comments=True, skip_whitespace=True)
    )


def independent_css(root):
    for tag in root.iter("style"):
        for rule in tinycss2.parse_stylesheet(
            tag.text or "", skip_comments=True, skip_whitespace=True
        ):
            if rule.type == "at-rule" and rule.lower_at_keyword == "page":
                if tinycss2.serialize(rule.prelude).strip():
                    return False
                for d in tinycss2.parse_blocks_contents(
                    rule.content or [], skip_comments=True, skip_whitespace=True
                ):
                    if d.type == "declaration" and d.lower_name in {"size", "margin"}:
                        continue
                    if (
                        d.type != "at-rule"
                        or d.lower_at_keyword
                        not in {"top-left", "top-right", "bottom-left", "bottom-right"}
                        or d.content is None
                    ):
                        return False
                    for item in tinycss2.parse_declaration_list(
                        d.content, skip_comments=True, skip_whitespace=True
                    ):
                        if item.type != "declaration" or item.lower_name not in {
                            "color",
                            "font",
                            "content",
                        }:
                            return False
                        if item.lower_name == "content" and any(
                            token.type not in {"whitespace", "string"}
                            and not (
                                token.type == "function"
                                and token.lower_name == "counter"
                                and tinycss2.serialize(token.arguments).strip() in {"page", "pages"}
                            )
                            for token in item.value
                        ):
                            return False
                continue
            if (
                rule.type != "qualified-rule"
                or any(
                    token.type not in {"ident", "hash", "whitespace"}
                    and not (token.type == "literal" and token.value in {".", ",", ">"})
                    for token in rule.prelude
                )
                or not simple_declarations(rule.content)
            ):
                return False
    # The original validator checks each inline style. Check profile eligibility once per value.
    return all(
        simple_declarations(s) for s in {e.get("style") for e in root.iter() if "style" in e.attrib}
    )


def signature(row):
    if (
        "id" in row.attrib
        or row.tag != "div"
        or not 1 <= len(row) <= 32
        or (row.text or "").strip(SPACE)
        or (row.tail or "").strip(SPACE)
    ):
        return None
    key = [tuple(sorted(row.attrib.items()))]
    for cell in row:
        text = cell.text or ""
        if (
            "id" in cell.attrib
            or cell.tag != "div"
            or len(cell)
            or not text.isprintable()
            or not PRINT_LINE.fullmatch(text)
            or text != text.strip(" ")
            or "  " in text
            or (cell.tail or "").strip(SPACE)
        ):
            return None
        key.append(tuple(sorted(cell.attrib.items())))
    return tuple(key)


@contextmanager
def children(body, replacements):
    original = list(body)
    body[:] = replacements
    try:
        yield
    finally:
        body[:] = original


class Column:
    def __init__(self, cell):
        self.cell = cell
        self.text = cell.children[0].children[0]
        self.layout = Layout(self.text.style)
        self.metrics = {}

    def width(self, text):
        if text not in self.metrics:
            self.layout.set_text(text)
            line, next_line = self.layout.get_first_line()
            width, height = line_size(line, self.text.style)
            baseline = pango.pango_layout_get_baseline(self.layout.layout) * FROM_UNITS
            self.metrics[text] = (
                width
                if next_line is None
                and height == self.text.height
                and baseline == self.text.baseline
                else None
            )
        return self.metrics[text]


def row_geometry(box):
    if (
        type(box) is not boxes.FlexBox
        or box.style["flex_direction"] != "row"
        or box.style["break_inside"] != "avoid"
        or box.style["direction"] != "ltr"
        or box.style["align_items"] not in {("normal",), ("stretch",)}
        or any(getattr(box, f"margin_{side}") for side in ("left", "right", "top", "bottom"))
        or len(box.children) != len(box.element)
    ):
        return None
    geometry, columns = [], []
    for source, cell in zip(box.element, box.children):
        if (
            type(cell) is not boxes.BlockBox
            or cell.element is not source
            or len(cell.children) != 1
            or type(cell.children[0]) is not boxes.LineBox
            or len(cell.children[0].children) != 1
            or type(cell.children[0].children[0]) is not boxes.TextBox
        ):
            return None
        if (
            any(
                getattr(cell, f"margin_{side}") or getattr(cell, f"border_{side}_width")
                for side in ("left", "right", "top", "bottom")
            )
            or cell.padding_top
            or cell.padding_bottom
            or cell.style["background_color"] == "currentcolor"
            or cell.style["background_color"].alpha
            or cell.children[0].position_y != box.content_box_y()
        ):
            return None
        style = cell.style
        fixed = (
            getattr(style["width"], "unit", None) == "px"
            and style["flex_basis"] == "auto"
            and not style["flex_grow"]
        )
        growing = (
            style["width"] == "auto"
            and getattr(style["flex_basis"], "value", None) == 0
            and style["flex_grow"] > 0
        )
        align = {"left": 0, "start": 0, "center": 0.5, "right": 1, "end": 1}.get(
            style["text_align_all"]
        )
        if not (fixed or growing) or align is None or style["direction"] != "ltr":
            return None
        col = Column(cell)
        if (
            col.text.style["font_size"] <= 0
            or col.text.position_y != box.content_box_y()
            or col.text.text != source.text
            or col.width(source.text) != col.text.width
        ):
            return None
        geometry.append(
            SimpleNamespace(
                basis=style["width"].value if fixed else 0.0,
                grow=style["flex_grow"],
                left=cell.padding_left,
                right=cell.padding_right,
                align=align,
                measured_x=cell.content_box_x(),
                measured_width=cell.width,
            )
        )
        columns.append(col)
    justify = box.style["justify_content"]
    if len(justify) != 1:
        return None
    model = RowLayout.solve(box.content_box_x(), box.width, justify[0], geometry)
    if model is None:
        return None
    locations = model.positions([col.text.width for col in columns])
    if locations is None or any(
        not math.isclose(x, col.text.position_x, abs_tol=1e-8) for x, col in zip(locations, columns)
    ):
        return None
    return model, columns


class RowPaint:
    def __init__(self, box, columns, page):
        self.box = box
        self.line_height = max(col.cell.children[0].height for col in columns)
        self.boxes_per_row = sum(1 for _ in box.descendants())
        self.text_styles = []
        for col in columns:
            nodes = []
            paint_box(col.text, page, None, None, nodes, [])
            if len(nodes) != 1:
                raise ValueError("missing text style")
            self.text_styles.append(
                (nodes[0]["properties"]["style"], col.text.baseline, col.text.style["font_size"])
            )
        fills = []
        paint_box(box, page, None, None, fills, [])
        sides = []
        bg = box.style["background_color"]
        if (box.style["color"] if bg == "currentcolor" else bg).alpha:
            sides.append("background")
        sides.extend(
            side
            for side in ("top", "bottom", "left", "right")
            if getattr(box, f"border_{side}_width") and box.style[f"border_{side}_style"] == "solid"
        )
        self.fills = list(zip(sides, (n["properties"]["style"] for n in fills), strict=True))


class Fragment:
    def __init__(self, template, rows):
        self.template = template
        self.rows = rows
        self.box_count = len(rows) * template.boxes_per_row
        self.node_count = len(rows) * (len(template.fills) + len(template.text_styles))

    def frames(self, start):
        box = self.template.box
        return row_frames(
            start,
            len(self.rows),
            self.template.line_height,
            (box.padding_top, box.padding_bottom),
            (box.border_top_width, box.border_bottom_width),
        )

    def height_at(self, start):
        last, _, height = self.frames(start)[-1]
        return (last + height) - start

    def paint(self, start, page):
        template = self.template
        box = template.box
        for (y, content, height), (texts, widths, xs) in zip(
            self.frames(start), self.rows, strict=True
        ):
            for side, original in template.fills:
                style = original.copy()
                style["top"] = pt(y + height - box.border_bottom_width if side == "bottom" else y)
                if side in {"background", "left", "right"}:
                    style["height"] = pt(height)
                yield {"type": "view", "properties": {"style": style}, "children": []}
            for (original, baseline, size), text, width, x in zip(
                template.text_styles, texts, widths, xs
            ):
                style = original.copy()
                style.update(
                    left=pt(x),
                    top=pt(content + baseline - 0.9 * size),
                    width=pt(min(page.width * 2, width + size * 2)),
                )
                yield {"type": "text", "properties": {"style": style}, "children": [text]}


def marker_style(height):
    return f"display:block;margin:0;padding:0;border:0;height:{height}px;break-inside:avoid"


def render_rows(doc, styles):
    """Return proven fragments, or None to render the untouched DOM with the same deadline."""
    root = doc.etree_element
    body = root.find("body")
    if body is None or len(body) < 8:
        return None
    original = list(body)
    groups = [(key, list(group)) for key, group in groupby(original, signature)]
    # One homogeneous region, between arbitrary static heading and closing blocks.
    runs = [group for key, group in groups if key is not None and len(group) >= 8]
    if len(runs) != 1 or not independent_css(root):
        return None
    (rows,) = runs
    start = original.index(rows[0])
    end = start + len(rows)
    fonts = FontConfiguration()
    with children(body, original[:start] + rows[:1] + original[end:]):
        probe = doc.render(stylesheets=styles, font_config=fonts)
    if len(probe.pages) != 1:
        return None
    page = probe.pages[0]._page_box
    # Only independently sized children of a normal, unfragmented body stack.
    parent = next((b for b in page.descendants() if b.element is body), None)
    html_box = page.children[0] if page.children else None
    if (
        type(parent) is not boxes.BlockBox
        or type(html_box) is not boxes.BlockBox
        or parent not in html_box.children
        or any(
            b.style["break_inside"] != "auto"
            or b.style["height"] != "auto"
            or b.padding_top
            or b.padding_bottom
            or b.border_top_width
            or b.border_bottom_width
            for b in (html_box, parent)
        )
    ):
        return None
    box = next((b for b in parent.children if b.element is rows[0]), None)
    if box is None or not (profile := row_geometry(box)):
        return None
    model, columns = profile
    height = box.border_height()
    ranges = interior_runs(
        len(rows),
        height,
        page.content_box_y() + page.height - box.position_y,
        page.height,
        box.padding_top + box.border_top_width,
        min(c.cell.children[0].height for c in columns),
    )
    if not ranges:
        return None

    template = RowPaint(box, columns, probe.pages[0])
    fragments = {}
    compact = original[:start]
    previous = 0
    for first, stop in ranges:
        compact.extend(rows[previous:first])
        placements = []
        for row in rows[first:stop]:
            texts = [cell.text for cell in row]
            widths = [col.width(text) for col, text in zip(columns, texts)]
            if None in widths or (positions := model.positions(widths)) is None:
                return None
            placements.append((texts, widths, positions))
        fragment = Fragment(template, placements)
        origin = page.content_box_y()
        if first == 1 and previous == 0:
            origin = box.position_y + box.border_height()
        elif first > previous:
            origin += height - box.padding_top - box.border_top_width
        marker = Element("div", {"style": marker_style(fragment.height_at(origin))})
        compact.append(marker)
        fragments[marker] = fragment
        previous = stop
    compact.extend(rows[previous:] + original[end:])
    with children(body, compact):
        # A retained boundary row can lose its top decoration when it continues.
        # Correct any resulting subpixel difference before laying out the following
        # real content. One retry bounds speculative work for unusual templates.
        for _ in range(2):
            result = doc.render(stylesheets=styles, font_config=fonts)
            changed = False
            for rendered in result.pages:
                for child in rendered._page_box.descendants():
                    if (fragment := fragments.get(child.element)) is not None:
                        exact = fragment.height_at(child.position_y)
                        if child.height != exact:
                            child.element.set("style", marker_style(exact))
                            changed = True
            if not changed:
                break
        else:
            return None

    # At a page start, prove that even the shortest line could not fit on the
    # previous page. Inside a page, require adjacency to an actual measured row.
    seen = set()
    last_space = None
    row_set = set(rows)
    top = box.padding_top + box.border_top_width
    min_line = min(c.cell.children[0].height for c in columns)
    for rendered in result.pages:
        parent = next((b for b in rendered._page_box.descendants() if b.element is body), None)
        if type(parent) is not boxes.BlockBox:
            return None
        prev = None
        for child in parent.children:
            if (fragment := fragments.get(child.element)) is not None:
                if prev is None:
                    if (
                        last_space is None
                        or last_space >= top + min_line - 1e-6
                        or not math.isclose(
                            child.position_y, rendered._page_box.content_box_y(), abs_tol=1e-7
                        )
                    ):
                        return None
                elif (
                    prev.element not in row_set
                    or type(prev) is not boxes.FlexBox
                    or not math.isclose(prev.height, box.height, abs_tol=1e-8)
                    or prev.width != box.width
                    or not math.isclose(
                        prev.position_y + prev.margin_height(), child.position_y, abs_tol=1e-7
                    )
                ):
                    return None
                if (
                    child.element in seen
                    or child.position_x != box.position_x
                    or len(child.children)
                    or not math.isclose(
                        child.border_height(), height * len(fragment.rows), abs_tol=1e-7
                    )
                    or child.position_y + child.border_height()
                    > rendered._page_box.content_box_y() + rendered._page_box.height + 1e-7
                ):
                    return None
                seen.add(child.element)
            prev = child
        last_space = None
        if prev is not None and (prev.element in fragments or prev.element in row_set):
            last_space = (
                rendered._page_box.content_box_y()
                + rendered._page_box.height
                - (prev.position_y + prev.margin_height())
            )
    return (result, fragments) if len(seen) == len(fragments) else None
