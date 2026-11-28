<?php

/**
 * Renders a small invoice to invoice.pdf.
 *
 *   PRESSJET_URL=http://localhost:8080 PRESSJET_API_KEY=pj_sk_... php examples/invoice.php
 */

declare(strict_types=1);

require __DIR__ . '/../vendor/autoload.php';

use Pressjet\Client;
use Pressjet\Exception\ApiException;
use Pressjet\Exception\PressjetException;

use function Pressjet\document;
use function Pressjet\page;
use function Pressjet\pageNumber;
use function Pressjet\text;
use function Pressjet\view;

$lines = [
    ['Design work', '$1,200.00'],
    ['Hosting (12 months)', '$240.00'],
];
$paid = getenv('INVOICE_PAID') === '1';

$invoice = document(
    ['title' => 'Invoice INV-001', 'author' => 'Example Co.'],
    page(
        ['size' => 'A4', 'style' => ['padding' => 40, 'fontFamily' => 'Helvetica', 'fontSize' => 10, 'color' => '#111827']],
        view(
            ['fixed' => true, 'style' => ['flexDirection' => 'row', 'justifyContent' => 'space-between', 'marginBottom' => 24]],
            text(['style' => ['fontSize' => 20, 'fontWeight' => 'bold']], 'Invoice'),
            text(['style' => ['color' => '#6b7280']], 'INV-001'),
        ),
        text([], 'Billed to ', text(['style' => ['fontWeight' => 'bold']], 'Acme Corp.')),
        view(
            ['style' => ['marginTop' => 16, 'borderTopWidth' => 1, 'borderTopColor' => '#e5e7eb', 'paddingTop' => 8]],
            array_map(
                static fn (array $line) => view(
                    ['wrap' => false, 'style' => ['flexDirection' => 'row', 'paddingVertical' => 4]],
                    text(['style' => ['flex' => 1]], $line[0]),
                    text(['style' => ['width' => 80, 'textAlign' => 'right']], $line[1]),
                ),
                $lines,
            ),
        ),
        $paid ? text(['style' => ['color' => '#16a34a', 'marginTop' => 16]], 'Paid, thank you.') : null,
        pageNumber('Page {pageNumber} of {totalPages}', style: ['position' => 'absolute', 'bottom' => 20, 'right' => 40, 'fontSize' => 8]),
    ),
);

$pressjet = new Client();

try {
    $pdf = $pressjet->generate($invoice);
} catch (ApiException $error) {
    fwrite(STDERR, $error->getMessage() . PHP_EOL);
    exit(1);
} catch (PressjetException $error) {
    fwrite(STDERR, 'Could not reach Pressjet: ' . $error->getMessage() . PHP_EOL);
    exit(1);
}

file_put_contents('invoice.pdf', $pdf);
echo 'Wrote invoice.pdf (' . strlen($pdf) . ' bytes)' . PHP_EOL;
