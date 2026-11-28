"""Builders for the Pressjet document tree.

Positional arguments are children; properties are keyword-only. Children that are ``None`` or
``False`` are dropped and nested lists or tuples are flattened, so conditional content reads
naturally::

    text("Total: ", amount, is_paid and text("PAID", style={"color": "green"}))

Properties left unset are omitted from the node, never sent as ``null``.
"""

import base64
import math
from collections.abc import Iterator, Sequence
from typing import Optional, Union, cast

from ._types import (
    BlockNode,
    BlockProperties,
    DocumentNode,
    DocumentProperties,
    ImageNode,
    ImageProperties,
    PageNode,
    PageProperties,
    PageSize,
    Style,
    TextContent,
    TextNode,
    TextProperties,
    ViewNode,
    ViewProperties,
)

BinaryData = Union[bytes, bytearray, memoryview]
"""Raw bytes; the SDK encodes them as standard padded base64."""

PageChild = Union[PageNode, None, bool, Sequence["PageChild"]]
"""A page, a skipped value (``None``/``False``), or a nested sequence of them."""

BlockChild = Union[BlockNode, None, bool, Sequence["BlockChild"]]
"""A view, text or image, a skipped value (``None``/``False``), or a nested sequence of them."""

TextChild = Union[str, int, float, TextNode, ImageNode, None, bool, Sequence["TextChild"]]
"""A string, a number (made a string), a text span, an inline image, a skipped value, or a
nested sequence of them."""

DEFAULT_PAGE_NUMBER_TEMPLATE = "{pageNumber} / {totalPages}"

_BLOCK_TYPES = frozenset({"view", "text", "image"})
_TEXT_NODE_TYPES = frozenset({"text", "image"})


def document(
    *pages: PageChild,
    title: Optional[str] = None,
    author: Optional[str] = None,
) -> DocumentNode:
    """The root node. Holds one or more pages; each page may flow onto several."""
    properties: DocumentProperties = {}
    if title is not None:
        properties["title"] = title
    if author is not None:
        properties["author"] = author
    children = [cast(PageNode, node) for node in _nodes(pages, frozenset({"page"}), "document")]
    return {"type": "document", "properties": properties, "children": children}


def page(
    *children: BlockChild,
    size: Optional[PageSize] = None,
    style: Optional[Style] = None,
) -> PageNode:
    """A page template. Content that does not fit continues on new pages of the same size."""
    properties: PageProperties = {}
    if size is not None:
        properties["size"] = size
    if style is not None:
        properties["style"] = style
    return {"type": "page", "properties": properties, "children": _blocks(children, "page")}


def view(
    *children: BlockChild,
    style: Optional[Style] = None,
    fixed: Optional[bool] = None,
    wrap: Optional[bool] = None,
    break_: Optional[bool] = None,
) -> ViewNode:
    """A flexbox container, like a ``div``.

    ``fixed`` repeats it on every page the parent spans, ``wrap=False`` keeps it on one page and
    ``break_=True`` starts it on a new page (``break`` is a Python keyword).
    """
    properties: ViewProperties = {}
    _set_block_properties(properties, style, fixed, wrap, break_)
    return {"type": "view", "properties": properties, "children": _blocks(children, "view")}


def text(
    *children: TextChild,
    style: Optional[Style] = None,
    fixed: Optional[bool] = None,
    wrap: Optional[bool] = None,
    break_: Optional[bool] = None,
) -> TextNode:
    """A paragraph. Strings are its text; nested text nodes are spans with their own style."""
    properties: TextProperties = {}
    _set_block_properties(properties, style, fixed, wrap, break_)
    return {"type": "text", "properties": properties, "children": list(_text_content(children))}


def image(
    src: Union[BinaryData, str],
    *,
    style: Optional[Style] = None,
    fixed: Optional[bool] = None,
    wrap: Optional[bool] = None,
    break_: Optional[bool] = None,
) -> ImageNode:
    """A PNG or JPEG image, never split across pages.

    ``src`` is the image's bytes (encoded as base64 here), or a string that is already base64
    or a ``data:`` URL and is passed through unchanged. Images are never fetched from a network.
    """
    properties: ImageProperties = {"src": encode_binary(src)}
    _set_block_properties(properties, style, fixed, wrap, break_)
    return {"type": "image", "properties": properties, "children": []}


def page_number(
    template: str = DEFAULT_PAGE_NUMBER_TEMPLATE,
    *,
    style: Optional[Style] = None,
    fixed: bool = True,
) -> TextNode:
    """A text node showing the page number; ``{pageNumber}`` and ``{totalPages}`` are filled in.

    It is ``fixed`` by default so it repeats on every page.
    """
    properties: TextProperties = {"fixed": fixed, "pageNumberText": template}
    if style is not None:
        properties["style"] = style
    return {"type": "text", "properties": properties, "children": []}


def encode_binary(data: Union[BinaryData, str]) -> str:
    """Standard padded base64 for bytes; a string is returned unchanged."""
    if isinstance(data, str):
        return data
    if isinstance(data, (bytes, bytearray, memoryview)):
        return base64.b64encode(data).decode("ascii")
    raise TypeError(f"expected bytes or a base64 string, got {type(data).__name__}")


def _set_block_properties(
    properties: BlockProperties,
    style: Optional[Style],
    fixed: Optional[bool],
    wrap: Optional[bool],
    break_: Optional[bool],
) -> None:
    if fixed is not None:
        properties["fixed"] = fixed
    if wrap is not None:
        properties["wrap"] = wrap
    if break_ is not None:
        properties["break"] = break_
    if style is not None:
        properties["style"] = style


def _blocks(children: Sequence[BlockChild], parent: str) -> list[BlockNode]:
    return [cast(BlockNode, node) for node in _nodes(children, _BLOCK_TYPES, parent)]


def _text_content(children: Sequence[TextChild]) -> Iterator[TextContent]:
    for child in _flatten(children):
        if isinstance(child, str):
            yield child
        elif isinstance(child, (int, float)):
            yield _number_text(child)
        else:
            yield cast(TextContent, _node(child, _TEXT_NODE_TYPES, "text"))


def _nodes(children: Sequence[object], allowed: frozenset[str], parent: str) -> Iterator[object]:
    for child in _flatten(children):
        yield _node(child, allowed, parent)


def _node(child: object, allowed: frozenset[str], parent: str) -> object:
    if isinstance(child, dict) and child.get("type") in allowed:
        return child
    kinds = ", ".join(sorted(allowed))
    raise TypeError(f"a {parent} holds {kinds} nodes, got {_describe(child)}")


def _flatten(children: Sequence[object]) -> Iterator[object]:
    for child in children:
        if child is None or child is False:
            continue
        if child is True:
            raise TypeError("True is not a valid child; use None or False to skip a child")
        if isinstance(child, Sequence) and not isinstance(child, (str, bytes, bytearray)):
            yield from _flatten(child)
        else:
            yield child


def _number_text(value: Union[int, float]) -> str:
    integral = isinstance(value, float) and math.isfinite(value) and value.is_integer()
    if integral and abs(value) < 1e21:
        return str(int(value))
    return str(value)


def _describe(value: object) -> str:
    if isinstance(value, dict):
        return f"a {value.get('type')!r} node" if "type" in value else "a dict without a type"
    if isinstance(value, str):
        return f"the string {value[:40]!r}"
    return type(value).__name__
