"""Convert a small, populated HTML invoice on stdin to a Pressjet document."""
import io
import json
import re
import sys

from tinyhtml5.parser import HTMLParser

MAX_BYTES = 16_384
MAX_MARKUP_OPENERS = 256
HTML_SPACE = re.compile(r"[ \t\n\f\r]+")
BLOCKS = {"h1", "h2", "p"}


class ProfileError(ValueError):
    """A document falls outside the local pilot profile."""


def compact(text):
    return HTML_SPACE.sub(" ", text or "").strip(" ")


def text_style(tag, source):
    style = {"marginBottom": 8}
    if tag in {"h1", "h2"}:
        style.update(fontSize=20 if tag == "h1" else 16, fontWeight="bold")
    for declaration in source.split(";"):
        if not declaration.strip():
            continue
        prop, _, value = declaration.partition(":")
        prop, value = prop.strip().lower(), value.strip().lower()
        if prop == "color" and re.fullmatch(r"#[0-9a-f]{6}", value):
            style["color"] = value
        elif prop == "text-align" and value in {"left", "right", "center"}:
            style["textAlign"] = value
        elif prop == "font-weight" and value in {"bold", "normal"}:
            style["fontWeight"] = value
        else:
            raise ProfileError("unsupported inline CSS declaration")
    return style


def import_invoice(data):
    if len(data) > MAX_BYTES or data.count(b"<") > MAX_MARKUP_OPENERS:
        raise ProfileError("input exceeds the pilot size or markup limit")
    try:
        source = data.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise ProfileError("expected UTF-8") from None
    parser = HTMLParser(namespace_html_elements=False)
    # A text stream makes a short string unambiguously content, never a filename.
    root = parser.parse(io.StringIO(source))
    if parser.errors:
        (line, column), _, _ = parser.errors[0]
        raise ProfileError(f"HTML parse error at line {line}, column {column}")

    if root.tag != "html" or [e.tag for e in root] != ["head", "body"]:
        raise ProfileError("expected an HTML document with a head and body")
    head, body = root
    if any(e.attrib or compact(e.text) or compact(e.tail) for e in (root, head, body)):
        raise ProfileError("unsupported document attributes or text outside blocks")
    if len(head) > 1 or any(
        e.tag != "title" or e.attrib or len(e) or compact(e.tail) for e in head
    ):
        raise ProfileError("only a plain title is supported in the head")

    children = []
    for index, block in enumerate(body, 1):
        if (block.tag not in BLOCKS or len(block) or compact(block.tail)
                or block.attrib.keys() - {"style"}):
            raise ProfileError(f"unsupported markup at body block {index}")
        try:
            style = text_style(block.tag, block.get("style", ""))
        except ProfileError as error:
            raise ProfileError(f"body block {index}: {error}") from None
        value = compact(block.text)
        if not value:
            raise ProfileError(f"expected text at body block {index}")
        children.append({"type": "text", "properties": {"style": style}, "children": [value]})
    if not children:
        raise ProfileError("expected at least one invoice block")
    page = {"type": "page", "properties": {"size": "A4", "style": {"padding": 40}},
            "children": children}
    properties = {"title": compact(head[0].text)} if len(head) else {}
    return {"type": "document", "properties": properties, "children": [page]}


if __name__ == "__main__":
    try:
        document = import_invoice(sys.stdin.buffer.read(MAX_BYTES + 1))
    except ProfileError as error:
        sys.exit(f"invoice import: {error}")
    print(json.dumps(document, ensure_ascii=False))
