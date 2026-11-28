<?php

declare(strict_types=1);

namespace Pressjet\Tests\Support;

use Pressjet\Document;
use Pressjet\Flow;

use function Pressjet\document;
use function Pressjet\image;
use function Pressjet\page;
use function Pressjet\pageNumber;
use function Pressjet\text;
use function Pressjet\view;

/**
 * The conformance fixtures of `spec/fixtures`, and those same documents built with the SDK.
 */
final class Fixtures
{
    public const LOGO_BASE64 = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg==';

    public static function path(string $name): string
    {
        return dirname(__DIR__, 4) . '/spec/fixtures/' . $name;
    }

    public static function json(string $name): mixed
    {
        $contents = file_get_contents(self::path($name));

        if ($contents === false) {
            throw new \RuntimeException('Missing fixture ' . $name);
        }

        return json_decode($contents, false, 512, JSON_THROW_ON_ERROR);
    }

    public static function logo(): string
    {
        return base64_decode(self::LOGO_BASE64, true) ?: throw new \LogicException('Bad logo fixture');
    }

    public static function invoice(): Document
    {
        return document(
            ['title' => 'Invoice INV-001', 'author' => 'Pressjet'],
            page(
                ['size' => 'A4', 'style' => ['padding' => 40, 'fontFamily' => 'Helvetica', 'fontSize' => 10, 'color' => '#111827']],
                view(
                    ['fixed' => true, 'style' => ['flexDirection' => 'row', 'justifyContent' => 'space-between', 'marginBottom' => 24]],
                    image(bytes: self::logo(), style: ['width' => 48, 'height' => 48]),
                    text(['style' => ['fontSize' => 20, 'fontWeight' => 'bold']], 'Invoice'),
                ),
                text([], 'Billed to ', text(['style' => ['fontWeight' => 'bold']], 'Acme Corp.')),
                view(
                    ['wrap' => false, 'style' => ['borderTopWidth' => 1, 'borderTopColor' => '#e5e7eb', 'paddingTop' => 8, 'marginTop' => 16]],
                    view(
                        ['style' => ['flexDirection' => 'row']],
                        text(['style' => ['flex' => 1]], 'Design work'),
                        text(['style' => ['width' => 80, 'textAlign' => 'right']], '$1,200.00'),
                    ),
                ),
                text(['break' => true], 'Terms and conditions'),
                pageNumber(
                    'Page {pageNumber} of {totalPages}',
                    style: ['position' => 'absolute', 'bottom' => 20, 'right' => 40, 'fontSize' => 8],
                ),
            ),
        );
    }

    public static function terms(): Flow
    {
        return new Flow(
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
    }
}
