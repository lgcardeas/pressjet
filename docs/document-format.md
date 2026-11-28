# Document format

A Pressjet document is JSON: a tree of nodes, each `{ "type", "properties", "children" }`. The
SDKs build it for you; this page describes what they build. The authoritative definition is
[spec/document.schema.json](../spec/document.schema.json).

```json
{
  "type": "document",
  "properties": { "title": "Report" },
  "children": [
    {
      "type": "page",
      "properties": { "size": "A4", "style": { "padding": 40, "fontFamily": "Helvetica" } },
      "children": [
        { "type": "text", "properties": { "style": { "fontSize": 24 } }, "children": ["Report"] },
        { "type": "view", "properties": { "style": { "flexDirection": "row", "gap": 12 } }, "children": [] }
      ]
    }
  ]
}
```

Every object is closed: an unknown node type, property or style is refused with a message that
names it and its place (`invalid_document`, see [errors](errors.md)). Nothing is guessed.

## Nodes

| Node | Properties | Children |
| --- | --- | --- |
| `document` | `title`, `author` (PDF metadata) | one or more `page` |
| `page` | `size`, `style` | `view`, `text`, `image` |
| `view` | `style`, `fixed`, `wrap`, `break`, `keepTogether` | `view`, `text`, `image` |
| `text` | `style`, `fixed`, `wrap`, `break`, `pageNumberText` | strings, `text`, `image` |
| `image` | `src` (required), `style`, `fixed`, `wrap`, `break` | none |

- **`page`** is a template, not a single sheet: its content flows onto as many pages of the same size
  and style as it needs. `size` is `LETTER` (default, 612 × 792 pt), `A4`, `LEGAL` or `A5`.
- **`text`** children are strings, or nested `text` nodes that act as spans with their own style
  (bold words in a sentence). Text inherits `color`, `fontFamily`, `fontSize`, `fontWeight`,
  `letterSpacing`, `lineHeight`, `textAlign` and `opacity` from its ancestors. An `image` inside a
  `text` node is accepted and checked, but not drawn yet; put images in a `view`.
- **`image`** `src` is PNG or JPEG bytes as base64, or a `data:` URL. Images are never fetched from
  the network. JPEG camera orientation is honored.

## Pagination

- **`fixed: true`** repeats a node on every page its parent spans: headers, footers, watermarks.
  Usually combined with `position: "absolute"`.
- **`wrap: false`** keeps a node whole: if it does not fit in the rest of the page, it moves to the
  next. Images never split.
- **`keepTogether: true`** on a wrapping view moves it as a group when it fits on a fresh page.
  A taller group paginates through its children. Use it on a signature section and set
  `wrap: false` on each signer to keep the writing area with its label.
- **`break: true`** starts the node on a new page.
- **`pageNumberText`** on a `text` node replaces its children with the template, filling in
  `{pageNumber}` and `{totalPages}`: `"Page {pageNumber} of {totalPages}"`.
- A row whose cells would be torn apart by a page break moves whole to the next page when it fits
  there.

## Signature fields and draft copies

Use an empty view for the writing area, followed by the signer's name. Apply the border only to
the writing area. These styles use points and reserve space for handwriting.

| Appearance | Writing area style |
| --- | --- |
| Line | `{"width":240,"height":52,"borderBottomWidth":0.75}` |
| Framed box | `{"width":240,"height":52,"borderWidth":0.75}` |
| Square | `{"width":84,"height":84,"borderWidth":0.75}` |

For a draft, place a fixed, absolutely positioned text or image first among the page's children
so the body paints over it. The [Python example](../sdks/python/examples/signatures.py) offers
a horizontal text watermark and an embedded transparent PNG for the diagonal version. Both
repeat on every sheet generated from that page template.

## Styles

Styles use CSS names in camelCase, applied in the order written (a longhand after a shorthand
overrides it).

**Layout (flexbox).** Every `view` is a flex container, column by default.
`flexDirection` (`column`, `row`, `column-reverse`, `row-reverse`), `flexWrap` (`nowrap`, `wrap`,
`wrap-reverse`), `justifyContent` (`flex-start`, `flex-end`, `center`, `space-between`,
`space-around`, `space-evenly`), `alignItems` and `alignSelf` (`flex-start`, `flex-end`, `center`,
`stretch`, `baseline`), `flex` (`1` means grow 1, shrink 1, basis 0; also `auto`, `none`,
`initial`, or `"grow shrink basis"`), `gap` (row, then optional column).

**Box.** `width`, `height`, `minWidth`, `minHeight`, `maxWidth`, `maxHeight`, `padding*`,
`margin*` (`padding: "8 16"` follows CSS: top/bottom then left/right; `paddingVertical` and
`paddingHorizontal` too), `position` (`relative`, `absolute`) with `top`, `right`, `bottom`,
`left`.

**Borders and background.** `borderWidth`, `borderColor`, `borderStyle` (`solid`, `dashed`,
`dotted`), or the shorthand `borderWidth: "1 solid #ddd"`; `borderTopWidth`, `borderBottomWidth`,
`borderTopColor`, `borderBottomColor`; `borderRadius`; `backgroundColor`; `opacity` (0–1).

**Text.** `fontFamily`, `fontSize`, `fontWeight` (100–900 or `normal`, `bold`, `semibold` …),
`color`, `letterSpacing`, `lineHeight` (a bare number or a percentage is a multiple of the font
size and is inherited as a multiple, as in CSS; a length such as `14pt` is absolute), `textAlign`
(`left`, `right`, `center`, `justify`).

**Images.** `objectFit` (`fill`, `contain`, `cover`, `none`, `scale-down`), `objectPosition`
(`"left top"`, `"center"`, lengths).

**Units.** Numbers are points (1/72 inch). Strings may use `pt`, `in`, `mm`, `cm`, `px`, `rem`
(18 pt), `vw` and `vh` (of the page), `%` (of the parent) and `auto` where it makes sense.

**Colors.** Any CSS color: `#rgb`, `#rrggbb`, `#rrggbbaa`, names, `rgb()`, `rgba()`, `hsl()`.

## Fonts

| `fontFamily` | Regular | Bold |
| --- | --- | --- |
| `Helvetica` (default) | Liberation Sans | Liberation Sans Bold |
| `Times-Roman` | Liberation Serif | Liberation Serif Bold |
| `Courier` | Liberation Mono | Liberation Mono Bold |
| `Archivo` | Archivo 400 | Archivo 600 |

The Liberation faces have the metrics of the PDF standard fonts and are embedded in every PDF, so
documents look the same in every reader. `fontWeight` 600 and above selects the bold face. Text
covers Latin, Greek and Cyrillic; characters a face lacks fall back to Liberation Sans, and then
to DejaVu Sans for arrows, mathematical and technical symbols, check marks and box drawing.
Characters no embedded face has are reported by the [layout report](layout-report.md). Custom
fonts, CJK, right-to-left scripts and emoji are on the [roadmap](roadmap.md).

## Text layout

Lines break at Unicode line-break opportunities, first fit, without automatic hyphenation; a word
wider than its line breaks between characters. `justify` spreads the spaces of every line but the
last.

## Limits

Each server sets its own limits (`GET /v1/info` reports them). The defaults: 200 pages, 20,000
nodes, nesting 32 deep, 24 million image pixels, 100,000 characters per string, numbers within
±100,000.

## Coming from react-pdf

The node kinds, property names and style names are react-pdf's, so a react-pdf component tree maps
one to one. Differences:

- Line breaking is first fit without hyphenation (react-pdf uses Knuth–Plass with English
  hyphenation), so a paragraph can break at different words.
- Rows stay whole across page breaks when they fit on the next page; react-pdf splits them.
- Standard fonts are embedded (with the same metrics), so PDFs are slightly larger and look the
  same everywhere.
- `Link`, `Svg`, `Canvas`, `Note` and form fields are not supported yet.
- Rendering is deterministic: the same document gives the same bytes (no creation date is written).
