"""Typed shapes of the Pressjet document format (``spec/document.schema.json``).

Every node is a plain ``dict`` of the shape ``{"type", "properties", "children"}`` that
``json.dumps`` serializes to the schema without further work. Keys keep the schema's camelCase.
"""

from typing import Literal, TypeAlias, TypedDict

Length: TypeAlias = float | str
"""Points as a number, or a string such as ``"12pt"``, ``"1in"``, ``"50%"`` or ``"auto"``."""

Color = str
"""A CSS color: name, ``#rgb``, ``#rrggbb``, ``#rrggbbaa``, ``rgb()``, ``rgba()``, ``hsl()``."""

Spacing: TypeAlias = float | str
"""A number of points, or one to four lengths separated by spaces in CSS order."""

FontFamily = Literal["Helvetica", "Times-Roman", "Courier", "Archivo"]
FontWeightName = Literal[
    "thin",
    "hairline",
    "ultralight",
    "extralight",
    "light",
    "normal",
    "medium",
    "semibold",
    "demibold",
    "bold",
    "ultrabold",
    "extrabold",
    "heavy",
    "black",
]
PageSize = Literal["LETTER", "A4", "LEGAL", "A5"]


class Style(TypedDict, total=False):
    """Every style property of ``spec/document.schema.json`` with its allowed values."""

    flex: float | str
    flexDirection: Literal["column", "row", "column-reverse", "row-reverse"]
    flexWrap: Literal["nowrap", "wrap", "wrap-reverse"]
    alignSelf: Literal["auto", "flex-start", "flex-end", "center", "stretch", "baseline"]
    alignItems: Literal["flex-start", "flex-end", "center", "stretch", "baseline"]
    justifyContent: Literal[
        "flex-start", "flex-end", "center", "space-between", "space-around", "space-evenly"
    ]
    gap: float | str
    width: Length
    height: Length
    maxWidth: Length
    maxHeight: Length
    minWidth: Length
    minHeight: Length
    top: Length
    bottom: Length
    left: Length
    right: Length
    padding: Spacing
    paddingVertical: Spacing
    paddingHorizontal: Spacing
    paddingTop: Length
    paddingBottom: Length
    paddingLeft: Length
    paddingRight: Length
    margin: Spacing
    marginTop: Length
    marginBottom: Length
    marginLeft: Length
    marginRight: Length
    fontFamily: FontFamily
    fontSize: Length
    fontWeight: float | FontWeightName
    letterSpacing: Length
    lineHeight: float | str
    textAlign: Literal["left", "right", "center", "justify"]
    color: Color
    backgroundColor: Color
    position: Literal["relative", "absolute"]
    borderRadius: Length
    borderWidth: float | str
    borderColor: Color
    borderStyle: Literal["solid", "dashed", "dotted"]
    borderTopWidth: Length
    borderBottomWidth: Length
    borderTopColor: Color
    borderBottomColor: Color
    objectFit: Literal["fill", "contain", "cover", "none", "scale-down"]
    objectPosition: str
    opacity: float


class DocumentProperties(TypedDict, total=False):
    title: str
    author: str


class PageProperties(TypedDict, total=False):
    style: Style
    size: PageSize


# "break" is a Python keyword, so these use the functional TypedDict syntax.
BlockProperties = TypedDict(
    "BlockProperties",
    {"style": Style, "fixed": bool, "wrap": bool, "break": bool},
    total=False,
)


class ViewProperties(BlockProperties, total=False):
    keepTogether: bool


class TextProperties(BlockProperties, total=False):
    pageNumberText: str


class _ImageSource(TypedDict):
    src: str


class ImageProperties(_ImageSource, BlockProperties, total=False):
    pass


class ImageNode(TypedDict):
    type: Literal["image"]
    properties: ImageProperties
    children: list[object]
    """Always empty: images hold no children."""


class TextNode(TypedDict):
    type: Literal["text"]
    properties: TextProperties
    children: list["TextContent"]


TextContent: TypeAlias = str | TextNode | ImageNode
"""What a text node holds: strings, nested text spans and inline images."""


class ViewNode(TypedDict):
    type: Literal["view"]
    properties: ViewProperties
    children: list["BlockNode"]


BlockNode: TypeAlias = ViewNode | TextNode | ImageNode
"""What a page or a view holds."""


class PageNode(TypedDict):
    type: Literal["page"]
    properties: PageProperties
    children: list[BlockNode]


class DocumentNode(TypedDict):
    type: Literal["document"]
    properties: DocumentProperties
    children: list[PageNode]


class RasterOptions(TypedDict, total=False):
    """Options for ``preview`` and ``rasterize`` (``RasterOptions`` in ``spec/openapi.yaml``)."""

    scale: float
    """Pixels per point, greater than 0 and at most 4. The server default is 1.25."""
    maximumPages: int
    """Rasterize only the first pages; ``total_pages`` still counts all of them."""
    maximumInputPixels: int
    mimeType: Literal["application/pdf", "image/png", "image/jpeg", "image/webp"]
    """What the rasterized bytes hold. The server default is ``application/pdf``."""
    maximumImageDimension: float
    """For an image input, the longest side of the output. The server default is 1600."""
