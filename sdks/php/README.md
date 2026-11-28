# Pressjet for PHP

**Beta 1** · [Install this SDK from the versioned GitHub release](https://github.com/tonysantana1492/pressjet/blob/v0.1.0-beta.1/docs/beta.md#choose-an-sdk).

The official PHP SDK for [Pressjet](https://github.com/tonysantana1492/pressjet), the open PDF
rendering service. It gives you builders for document trees and a client for the Pressjet HTTP API.

- PHP 8.3 or newer, with `ext-curl` and `ext-json`. No other runtime dependencies.
- Typed for PHPStan and editors: style keys and values are documented array shapes.
- Retries, timeouts and response size limits built in; every server refusal becomes a typed exception.

## Install

Use the [Composer path-repository instructions](https://github.com/tonysantana1492/pressjet/blob/v0.1.0-beta.1/docs/beta.md#choose-an-sdk) with the PHP SDK archive.

## Quick start

```php
use Pressjet\Client;

use function Pressjet\{document, page, view, text, pageNumber};

$pressjet = new Client(apiKey: 'pj_sk_...', baseUrl: 'https://pdf.example.com');

$invoice = document(
    ['title' => 'Invoice INV-001'],
    page(
        ['size' => 'A4', 'style' => ['padding' => 40, 'fontFamily' => 'Helvetica', 'fontSize' => 10]],
        text(['style' => ['fontSize' => 20, 'fontWeight' => 'bold']], 'Invoice'),
        text([], 'Billed to ', text(['style' => ['fontWeight' => 'bold']], 'Acme Corp.')),
        pageNumber('Page {pageNumber} of {totalPages}', style: ['position' => 'absolute', 'bottom' => 20, 'right' => 40]),
    ),
);

file_put_contents('invoice.pdf', $pressjet->generate($invoice));
```

A complete example is in [`examples/invoice.php`](examples/invoice.php).

## Builders

```php
use function Pressjet\{document, page, view, text, image, pageNumber};
```

| Builder | Properties | Children |
| --- | --- | --- |
| `document(array $properties, ...$pages)` | `title`, `author` | pages |
| `page(array $properties, ...$children)` | `size` (`LETTER`, `A4`, `LEGAL`, `A5`), `style` | views, text, images |
| `view(array $properties, ...$children)` | `style`, `fixed`, `wrap`, `break`, `keepTogether` | views, text, images |
| `text(array $properties, ...$children)` | `style`, `fixed`, `wrap`, `break`, `pageNumberText` | strings, numbers, text, images |
| `image(src: ..., bytes: ..., style: ..., fixed: ..., wrap: ..., break: ...)` | named arguments | none |
| `pageNumber(string $template = '{pageNumber} / {totalPages}', style: ..., fixed: true)` | named arguments | none |

- `fixed` repeats a node on every page its parent spans (headers, footers), `wrap: false` keeps it
  on one page, and `break: true` starts it on a new page.
- Children that are `null` or `false` are dropped and arrays (or any iterable) are flattened, so
  conditional and repeated content reads naturally:

  ```php
  view([],
      array_map(fn ($line) => text([], $line), $lines),
      $paid ? text([], 'Paid') : null,
  );
  ```

- Numbers inside `text()` become strings. Properties left unset or `null` are omitted.
- Unknown property or style keys, and children a node cannot hold (a string inside a `view()`, for
  example), throw `InvalidArgumentException` when the node is built.
- Nodes are plain values (`$node->type`, `$node->properties`, `$node->children`) that serialize
  with `json_encode()` or `$node->toJson()` exactly as
  [`spec/document.schema.json`](../../spec/document.schema.json) expects.

### Styles

A style is an associative array. Every builder documents the full style shape, so PHPStan and
editors complete keys and check values such as `'fontWeight' => 'bold'` or
`'justifyContent' => 'space-between'`. To type a style in your own code:

```php
/**
 * @phpstan-import-type StyleArray from \Pressjet\Style
 */
final class Theme
{
    /** @var StyleArray */
    public const HEADING = ['fontSize' => 20, 'fontWeight' => 'bold'];
}
```

`Pressjet\Style::KEYS` lists every allowed key. Lengths are points as numbers, or strings such as
`'12mm'`, `'50%'` or `'auto'`.

### Images and binary input

PHP has one string type for text and bytes, so the SDK makes the difference explicit:

- `image(bytes: file_get_contents('logo.png'))` takes the raw PNG or JPEG file contents; the SDK
  base64-encodes them.
- `image(src: 'data:image/png;base64,...')` takes base64 or a `data:` URL and sends it unchanged.

Client methods that take files (`merge`, `draw`'s appended PDFs, `rasterize`, `sign`) treat a
plain string as raw bytes and base64-encode it. Wrap an already encoded value in `Pressjet\Base64`
to send it unchanged:

```php
use Pressjet\Base64;

$pressjet->merge([$pdfBytes, new Base64($pdfAsBase64)]);
```

## Client

```php
$pdf = $pressjet->generate($document);                       // PDF bytes

$preview = $pressjet->preview($document, ['scale' => 1.5]);  // Pressjet\Preview
$preview->pdf;                                               // PDF bytes
$preview->totalPages;
$preview->pages[0]->png;                                     // PNG bytes, plus pageNumber, width, height

$report = $pressjet->check($document);                       // Pressjet\Check, the layout report
$report->ok;                                                 // false when a diagnostic is an error
foreach ($report->diagnostics as $problem) {                 // Pressjet\Diagnostic
    echo "{$problem->code} at {$problem->pointer}: {$problem->fix}\n";
}
$report = $pressjet->check(json_decode($modelOutput));       // JSON decoded to objects, not arrays

$pdf = $pressjet->draw($flow, appendPdfs: [$otherPdf]);       // Pressjet\Flow or an array
$pdf = $pressjet->merge([$first, $second]);
$raster = $pressjet->rasterize($pdf, ['maximumPages' => 1]); // Pressjet\Raster
$raster = $pressjet->rasterize($png, ['mimeType' => 'image/png']);
$signed = $pressjet->sign($pdf, name: 'Ada Lovelace', reason: 'Approved', signingTime: new DateTimeImmutable());

$pressjet->info();    // ['name' => 'pressjet', 'version' => ..., 'operations' => [...], 'limits' => [...]]
$pressjet->health();  // ['status' => 'ok', 'version' => ...]
```

Raster options are `scale`, `maximumPages`, `maximumInputPixels`, `mimeType` and
`maximumImageDimension` (see [`spec/openapi.yaml`](../../spec/openapi.yaml)). `signingTime` is sent
as RFC 3339 in UTC. Servers without a signing certificate refuse `sign()` with
`signing_not_configured`.

### Flows

A flow draws long plain text (terms, logs) on fixed pages without a layout tree
([`spec/flow.schema.json`](../../spec/flow.schema.json)):

```php
use Pressjet\Flow;

$terms = new Flow(
    page: ['width' => 612, 'height' => 792, 'margin' => 48],
    defaults: ['size' => 11, 'gap' => 6],
    title: 'Terms',
    commands: [
        Flow::text('Terms of service', font: 'bold', size: 16, gap: 12),
        Flow::text('These terms apply to every order.'),
        Flow::space(12),
        Flow::pageBreak(),
        Flow::text('Second page'),
    ],
    footer: ['text' => 'Page {pageNumber} of {totalPages}', 'x' => 48, 'y' => 24, 'size' => 8, 'color' => [0.4, 0.4, 0.4]],
);

$pdf = $pressjet->draw($terms);
```

`Flow::reserve($points)` starts a new page unless that much room is left, and
`Flow::image(bytes: ...)` or `Flow::image(src: ...)` draws an image.

## Configuration

```php
$pressjet = new Client(
    apiKey: 'pj_sk_...',            // default: PRESSJET_API_KEY
    baseUrl: 'https://pdf.example.com', // default: PRESSJET_URL, else http://localhost:8080
    timeout: 60.0,                 // seconds for a whole call, including retries
    maxRetries: 2,                 // after 429, 502, 503, 504 and connection failures
    maxResponseBytes: 128 * 1024 * 1024,
    headers: ['X-Tenant' => 'acme'],
);
```

Every request sends `Authorization: Bearer <key>`, `User-Agent: pressjet-php/<version>` and a fresh
`X-Request-Id` (kept across the retries of one call). Rendering is a pure function of the request,
so every operation is safe to retry: the client waits for `Retry-After` when the server sends it,
and otherwise backs off from 0.5 s, doubling each time with ±25% jitter, capped at 8 s and never
past the timeout.

Override the timeout or add headers for one call with `RequestOptions`, the last argument of every
method:

```php
use Pressjet\RequestOptions;

$pressjet->generate($document, new RequestOptions(timeout: 10.0, headers: ['X-Request-Id' => $traceId]));
```

### Custom HTTP transport

Requests go through `Pressjet\Http\Transport`, a one-method interface
(`send(Request): Response`). The default is `Pressjet\Http\CurlTransport`. To use another HTTP
stack, such as a PSR-18 client, implement the interface and pass it as
`new Client(transport: $yourTransport)`. The client keeps retries, errors and decoding; a transport
only moves bytes and throws `ConnectionException`, `TimeoutException` or
`ResponseTooLargeException`.

## Errors

Everything the client throws while talking to a server extends
`Pressjet\Exception\PressjetException`:

| Exception | When |
| --- | --- |
| `ApiException` | The server refused the request. |
| `ConnectionException` | The server could not be reached (after retries). `getCode()` is the curl error number. |
| `TimeoutException` | The call, including retries, passed its timeout. `getPrevious()` keeps the last failure. |
| `ResponseTooLargeException` | The answer was larger than `maxResponseBytes`. |
| `UnexpectedResponseException` | A successful answer did not have the promised shape. |

`ApiException` carries the problem document:

```php
use Pressjet\ErrorCode;
use Pressjet\Exception\ApiException;

try {
    $pressjet->generate($document);
} catch (ApiException $error) {
    $error->status;     // 422
    $error->errorCode;  // 'invalid_document'
    $error->title;      // 'The document cannot be rendered'
    $error->detail;     // what is wrong and where, as a JSON Pointer: '... at /children/0/properties/size'
    $error->requestId;  // quote it when asking for support
    $error->retryAfter; // seconds, on 429 and 503

    if ($error->is(ErrorCode::InvalidDocument)) {
        // ...
    }

    echo $error->getMessage(); // "<title>: <detail> (<code>, request <requestId>)"
}
```

The code is `$error->errorCode` rather than `$error->code` because PHP reserves `Exception::$code`
for an integer; `getCode()` returns the HTTP status. `Pressjet\ErrorCode` lists every code the API
defines, and `$error->errorCodeEnum()` returns it (or `null`). An answer that is not a problem
document gets the code `http_<status>`.

Mistakes in your own input, such as an unknown style key, throw `InvalidArgumentException` before
any request is sent.

## Development

PHP is only needed inside Docker:

```sh
docker run --rm -v "$PWD:/app" -w /app composer:2 composer install
docker run --rm -v "$PWD:/app" -w /app composer:2 vendor/bin/phpstan analyse
docker run --rm -v "$PWD:/app" -w /app composer:2 vendor/bin/phpunit
```

Integration tests run when `PRESSJET_TEST_URL` and `PRESSJET_TEST_API_KEY` are set; start a server
with `scripts/test-server.sh` at the repository root and pass `--network host` plus both variables
to the test container.

## Links

- [SDK design](../../docs/sdk-design.md)
- [HTTP API](../../spec/openapi.yaml), [document format](../../spec/document.schema.json),
  [flow format](../../spec/flow.schema.json)

## License

Apache-2.0. See [LICENSE](LICENSE).

## HTML invoices

With HTML enabled on the server, `$client->html('<p>Invoice 42</p>')` returns PDF bytes. Pass print stylesheets, image attachments and the optional PDF/UA-1 profile in the HTML settings. [Deployment and limits](../../docs/self-hosting.md#print-existing-html-invoices)
