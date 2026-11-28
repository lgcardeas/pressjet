<?php

declare(strict_types=1);

namespace Pressjet;

/**
 * The answer of {@see Client::preview()}: the PDF and an image of its pages.
 */
final class Preview
{
    /**
     * @param string $pdf The PDF file contents.
     * @param int $totalPages Every page of the PDF, even when `maximumPages` limited `pages`.
     * @param list<PageImage> $pages
     */
    public function __construct(
        public readonly string $pdf,
        public readonly int $totalPages,
        public readonly array $pages,
    ) {
    }
}
