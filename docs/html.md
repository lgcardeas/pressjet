# HTML

Pressjet prints HTML with the same engine as JSON documents. The HTML and its print CSS are
compiled into the [native document format](document-format.md), then laid out, paginated and
written like any document: same speed, same fonts, same layout report, same PDF/A and PDF/UA.

```bash
pressjet render lease.html -o lease.pdf      # images and font files beside it are read
pressjet check lease.html                    # the compiler's findings, then the layout report
pressjet compile lease.html > lease.json     # the native document, to keep as a template
```

Over HTTP, `POST /v1/html` takes `{ "version": 1, "html": "…" }` with optional `stylesheets`,
`images` (names mapped to base64), `omitImages`, `fontFamily` (the default family), `fonts`,
`profile` (`pdf-ua-1`, `pdf-a-2b`), `conformance`, `created` and `lang`. `POST /v1/check` takes the
same body and answers with every finding at once. Nothing is fetched from the network.

## What the compiler reads

- **The cascade.** Browser defaults (margins of paragraphs and headings, list indents, bold
  headings, `body { margin: 8px }`), `<style>` elements, `stylesheets`, `style` attributes,
  specificity, `!important`, inheritance, `inherit`. Selectors: type, class, id, attribute,
  descendant, child, `:first-child`, `:last-child`, `:only-child`, `:first-of-type`,
  `:last-of-type` and `:nth-*(an+b)`.
- **Boxes.** Block flow with collapsing margins, inline formatting with nested spans, `<br>`,
  white-space collapsing, `display: flex` with its properties, `display: grid` with explicit
  `grid-template-columns` (`fr`, lengths, percentages, `repeat()`) and `gap`, `position`
  (`absolute`; `fixed` repeats on every page), widths, heights, `box-sizing`, margins, padding,
  borders on each side, radius, background colour, opacity, `visibility`, `transform`.
- **Text.** Font family lists, sizes (keywords, `em`, `rem`, `%`), weights, `italic`,
  `text-decoration`, `text-transform`, `letter-spacing`, `line-height`, `text-align: justify`,
  `orphans`, `widows`, `white-space: pre`.
- **Lists.** Markers drawn outside as browsers draw them (disc, circle, square as shapes; decimal,
  roman and alphabetic numbers as text), `start` and `value`, `list-style-position: inside`.
- **Tables.** Rows as rows, cells centred in their row (`vertical-align`), `<thead>` rows repeated
  on every page, columns sharing the width in proportion to their longest content or their stated
  width, `colspan`, collapsed borders drawn once or cells spaced by `border-spacing`.
- **Pages.** `@page` size (named, `landscape`, or two lengths) and margins; margin boxes
  (`@top-left` … `@bottom-right`) with strings and `counter(page)` and `counter(pages)`;
  running elements (`position: running(name)` placed by `content: element(name)`);
  `::before` and `::after` content with strings, `attr()` and the page counters; `break-before`,
  `break-after` and `break-inside` (and the `page-break-*` names); `@media print`.
- **Fonts and images.** `@font-face` with an embedded `data:` URL or an attached file; images
  as attachments or `data:` URLs, in blocks or in a line of text.
- **Structure.** Headings, paragraphs, lists, tables, header cells, sections, captions and image
  alternatives carry their roles, so `profile: "pdf-ua-1"` writes a tagged PDF from ordinary
  semantic HTML.

What it cannot honour (`float`, `box-shadow`, unsupported selectors such as `:not()`, scripts) is
reported as `ignored_css` or `ignored_html` and left out, as a browser ignores what it does not
know. Two things stop a document: an image that is not attached (`missing_resource`) and a font
family that is not available with no generic family after it (`font_substituted`). A family that
is not available but has a fallback is reported and the fallback is used.

## How close it is to Chrome

PitaRent's synthetic lease set (a notice, an addendum and three leases of 9 to 45 pages, in
[bench/leases](../bench/leases/README.md)) is rendered from its original HTML and compared with
Gotenberg (Chromium) by poppler: same text word for word, same page count, and every page
starting at the same word, in all five documents. The 19-page lease compiles and renders in 56 ms
with the CLI, process start included.

Differences that remain: Chromium lays out tables with its own auto algorithm, so column widths
can differ by a few points; floats are not supported.

## The reference engine

A deployment can also run the optional WeasyPrint service ([self-hosting](self-hosting.md)) and
ask for it with `"engine": "reference"`, to compare. It accepts a stricter profile and is slower;
its refusals list every element, property and font it refused. The `x-pressjet-engine` response
header says which engine printed a PDF.
