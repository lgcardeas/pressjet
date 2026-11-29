<?php
// Benchmark-only HTTP adapter for dompdf: POST /render with HTML, answers the PDF.
// dompdf has no @page margin boxes, so the page footer is written with its canvas page_text,
// the way dompdf applications number pages.

require '/opt/bench/vendor/autoload.php';

use Dompdf\Dompdf;
use Dompdf\Options;

if ($_SERVER['REQUEST_METHOD'] !== 'POST' || parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH) !== '/render') {
    http_response_code(400);
    exit;
}

$html = file_get_contents('php://input');

if ($html === false || $html === '' || strlen($html) > 8 * 1024 * 1024) {
    http_response_code(400);
    exit;
}

$options = new Options();
$options->setIsRemoteEnabled(false);
$options->setDefaultFont('Helvetica');
$options->setChroot('/opt/bench');
$options->setFontCache('/tmp');
$options->setTempDir('/tmp');

$dompdf = new Dompdf($options);
$dompdf->loadHtml($html, 'UTF-8');
$dompdf->render();

$canvas = $dompdf->getCanvas();
$font = $dompdf->getFontMetrics()->getFont('Helvetica');
$canvas->page_text(32, $canvas->get_height() - 30, 'Page {PAGE_NUM} of {PAGE_COUNT}', $font, 7, [0.42, 0.45, 0.5]);

$pdf = $dompdf->output();

header('Content-Type: application/pdf');
header('Content-Length: ' . strlen($pdf));
echo $pdf;
