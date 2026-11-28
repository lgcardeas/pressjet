"""The official Python SDK for Pressjet, an open PDF rendering service.

Build a document with the builders and render it with a client::

    import pressjet
    from pressjet import document, page, text

    with pressjet.Client() as client:
        pdf = client.generate(document(page(text("Hello")), title="Hello"))
"""

from ._builders import (
    DEFAULT_PAGE_NUMBER_TEMPLATE,
    BinaryData,
    BlockChild,
    PageChild,
    TextChild,
    document,
    image,
    page,
    page_number,
    text,
    view,
)
from ._client import (
    AsyncClient,
    Binary,
    Client,
    Document,
    Flow,
    HtmlOptions,
    PageImage,
    Preview,
    Raster,
)
from ._errors import (
    APIError,
    ErrorCode,
    PressjetConnectionError,
    PressjetError,
    PressjetTimeoutError,
    ResponseTooLargeError,
)
from ._transport import (
    DEFAULT_BASE_URL,
    DEFAULT_MAX_RESPONSE_BYTES,
    DEFAULT_MAX_RETRIES,
    DEFAULT_TIMEOUT,
)
from ._types import (
    BlockNode,
    Color,
    DocumentNode,
    DocumentProperties,
    FontFamily,
    FontWeightName,
    ImageNode,
    ImageProperties,
    Length,
    PageNode,
    PageProperties,
    PageSize,
    RasterOptions,
    Spacing,
    Style,
    TextContent,
    TextNode,
    TextProperties,
    ViewNode,
    ViewProperties,
)
from ._version import __version__

__all__ = [
    "DEFAULT_BASE_URL",
    "DEFAULT_MAX_RESPONSE_BYTES",
    "DEFAULT_MAX_RETRIES",
    "DEFAULT_PAGE_NUMBER_TEMPLATE",
    "DEFAULT_TIMEOUT",
    "APIError",
    "AsyncClient",
    "Binary",
    "BinaryData",
    "BlockChild",
    "BlockNode",
    "Client",
    "Color",
    "Document",
    "DocumentNode",
    "DocumentProperties",
    "ErrorCode",
    "Flow",
    "FontFamily",
    "FontWeightName",
    "HtmlOptions",
    "ImageNode",
    "ImageProperties",
    "Length",
    "PageChild",
    "PageImage",
    "PageNode",
    "PageProperties",
    "PageSize",
    "PressjetConnectionError",
    "PressjetError",
    "PressjetTimeoutError",
    "Preview",
    "Raster",
    "RasterOptions",
    "ResponseTooLargeError",
    "Spacing",
    "Style",
    "TextChild",
    "TextContent",
    "TextNode",
    "TextProperties",
    "ViewNode",
    "ViewProperties",
    "__version__",
    "document",
    "image",
    "page",
    "page_number",
    "text",
    "view",
]
