# Pressjet Go SDK

**Beta 1** · [Install this SDK from the versioned GitHub release](https://github.com/tonysantana1492/pressjet/blob/v0.1.0-beta.1/docs/beta.md#choose-an-sdk).

The official Go client for [Pressjet](https://github.com/tonysantana1492/pressjet), an open PDF
rendering service. Build a document tree with typed builders, send it to a Pressjet server, and get
PDF bytes back. Standard library only; Go 1.26 or newer.

## Install

```sh
go get github.com/tonysantana1492/pressjet/sdks/go@v0.1.0-beta.1
```

```go
import pressjet "github.com/tonysantana1492/pressjet/sdks/go"
```

## Quick start

```go
client := pressjet.NewClient() // reads PRESSJET_API_KEY and PRESSJET_URL

doc := pressjet.Document(pressjet.DocumentProps{Title: "Invoice INV-001"},
	pressjet.Page(pressjet.PageProps{Size: pressjet.A4, Style: &pressjet.Style{Padding: pressjet.Pt(40)}},
		pressjet.Text(pressjet.TextProps{Style: &pressjet.Style{
			FontSize: pressjet.Pt(20), FontWeight: pressjet.FontWeightBold,
		}}, "Invoice"),
		pressjet.Text(pressjet.TextProps{}, "Billed to ",
			pressjet.Text(pressjet.TextProps{Style: &pressjet.Style{FontWeight: pressjet.FontWeightBold}},
				"Acme Corp.")),
		pressjet.PageNumber("Page {pageNumber} of {totalPages}", pressjet.PageNumberProps{}),
	),
)

pdf, err := client.Generate(ctx, doc)
```

A complete program is in [`examples/invoice`](examples/invoice/main.go).

## Operations

Every method takes a `context.Context` first.

| Method | Returns |
| --- | --- |
| `Generate(ctx, doc)` | PDF bytes |
| `Preview(ctx, doc, *RasterOptions)` | `*PreviewResult{PDF, TotalPages, Pages}` with decoded PNG bytes per page |
| `Check(ctx, doc)` | `*CheckResult{OK, PageCount, Pages, Diagnostics, Dropped}`, the layout report; `doc` may be a `*Node` or any JSON value such as a `json.RawMessage` |
| `Draw(ctx, flow, appendPDFs...)` | PDF bytes |
| `Merge(ctx, pdfs...)` | PDF bytes |
| `Rasterize(ctx, data, *RasterOptions)` | `*RasterResult{TotalPages, Pages}` |
| `Sign(ctx, pdf, SignatureDetails{Name, Reason, SigningTime})` | signed PDF bytes |
| `Info(ctx)` | `*ServerInfo` (operations, fonts, page sizes, limits) |
| `Health(ctx)` | `*HealthStatus{Status, Version}` |

Byte inputs are base64-encoded for you. `RasterOptions` may be `nil` to use the server defaults.
`SigningTime` is sent as RFC 3339 in UTC; a zero time means now.

## Builders

```text
Document(DocumentProps{Title, Author}, pages...)
Page(PageProps{Size, Style}, children...)
View(ViewProps{Style, Fixed, Wrap, Break, KeepTogether}, children...)
Text(TextProps{Style, Fixed, Wrap, Break}, children...)   strings, numbers, text and image nodes
Image(ImageProps{Src, Style, Fixed, Wrap, Break})         Src: []byte, base64 string or data: URL
PageNumber(template, PageNumberProps{Style, Fixed})        "" means "{pageNumber} / {totalPages}"; fixed by default
```

- `nil` children and `false` are dropped, and slices are flattened, so conditional content reads
  naturally. Numbers become strings.
- Every builder returns a `*Node`, a plain struct that marshals to `{type, properties, children}`.
  Unset properties are omitted.
- `Fixed`, `Wrap` and `Break` are `*bool`, so `pressjet.Bool(false)` is sent while an unset value
  is omitted.
- `Style` has one field per style property. Enumerated values have typed constants
  (`pressjet.FlexDirectionRow`, `pressjet.JustifySpaceBetween`, `pressjet.FontHelvetica`, ...).
  Lengths use `*Length`: `pressjet.Pt(10)`, `pressjet.Num(1)` (bare numbers such as flex),
  `pressjet.Pct(50)`, `pressjet.Len("2cm")` or `pressjet.Auto`. Numeric font weights use
  `pressjet.Weight(600)`; opacity uses `pressjet.Float(0.5)`.

For long plain text (terms, logs), `Flow` describes commands drawn on fixed pages:

```go
flow := pressjet.Flow{
	Page:     pressjet.FlowPage{Width: 612, Height: 792, Margin: 48},
	Defaults: pressjet.FlowDefaults{Size: 11, Gap: 6},
	Commands: []pressjet.FlowCommand{
		{Type: pressjet.FlowText, Text: "Terms of service", Font: pressjet.FlowFontBold, Size: 16},
		{Type: pressjet.FlowSpace, Amount: 12},
		{Type: pressjet.FlowPageBreak},
		{Type: pressjet.FlowText, Text: "Second page"},
	},
}
pdf, err := client.Draw(ctx, flow)
```

## Errors

Every refusal is a `*pressjet.Error` with `Status`, `Code`, `Title`, `Detail`, `Type`,
`RequestID` and `RetryAfter`. Its message reads `"<title>: <detail> (<code>, request <id>)"`.

```go
pdf, err := client.Generate(ctx, doc)
var problem *pressjet.Error
switch {
case errors.As(err, &problem) && problem.Code == pressjet.CodeInvalidDocument:
	log.Printf("fix the document: %s", problem.Detail) // names a JSON Pointer such as /children/0
case errors.Is(err, context.DeadlineExceeded):
	log.Print("timed out") // the error is a *pressjet.TimeoutError
case err != nil:
	log.Print(err)
}
```

- Constants list every code: `CodeUnauthorized`, `CodeRateLimited`, `CodeInvalidDocument`, ...
  An answer that is not a problem document gets the code `http_<status>` (`pressjet.HTTPCode(502)`).
- `errors.Is(err, &pressjet.Error{Code: pressjet.CodeUnauthorized})` matches by code.
- Connection failures are `*pressjet.ConnectionError`; timeouts are `*pressjet.TimeoutError`. Both
  wrap their cause. A canceled context returns an error wrapping `context.Canceled`.
- An answer larger than the response limit returns an error wrapping `pressjet.ErrResponseTooLarge`.
- `pressjet.IsRetryable(err)` reports the cases the client already retries.

## Configuration

| Option | Default |
| --- | --- |
| `WithAPIKey(key)` | `PRESSJET_API_KEY`; sent as `Authorization: Bearer <key>` |
| `WithBaseURL(url)` | `PRESSJET_URL`, else `http://localhost:8080` |
| `WithTimeout(d)` | 60 s for the whole call, retries included; 0 disables it |
| `WithMaxRetries(n)` | 2 |
| `WithMaxResponseBytes(n)` | 128 MiB |
| `WithHeader(key, value)` | none; added to every request |
| `WithHTTPClient(c)` | a new `http.Client` |

Calls are retried after 429, 502, 503, 504 and connection failures. The client waits for
`Retry-After` when the server sends it, otherwise 0.5 s × 2^attempt with ±25% jitter, capped at
8 s, and never past the timeout or the context deadline. Every request sends
`User-Agent: pressjet-go/<version>` and a fresh `X-Request-Id`.

Per call, the context's deadline shortens the timeout, and `pressjet.ContextWithHeaders(ctx, h)`
adds headers.

## Tests

```sh
go test ./...
```

Integration tests run against a real server when `PRESSJET_TEST_URL` and `PRESSJET_TEST_API_KEY`
are set (`scripts/test-server.sh` in the repository starts one) and are skipped otherwise.

## Documentation

- [HTTP API](../../spec/openapi.yaml), [document format](../../spec/document.schema.json) and
  [flow format](../../spec/flow.schema.json)
- [SDK design](../../docs/sdk-design.md)
- [Package reference](https://pkg.go.dev/github.com/tonysantana1492/pressjet/sdks/go)

## License

Apache-2.0. See [LICENSE](LICENSE).

## HTML invoices

With HTML enabled on the server, `client.HTML(ctx, "<p>Invoice 42</p>", nil)` returns PDF bytes. Pass print stylesheets, image attachments and the optional PDF/UA-1 profile in the HTML settings. [Deployment and limits](../../docs/self-hosting.md#print-existing-html-invoices)
