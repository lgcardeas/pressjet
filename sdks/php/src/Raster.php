<?php

declare(strict_types=1);

namespace Pressjet;

/**
 * The answer of {@see Client::rasterize()}.
 */
final class Raster
{
    /**
     * @param int $totalPages Every page of the input, even when `maximumPages` limited `pages`.
     * @param list<PageImage> $pages
     */
    public function __construct(
        public readonly int $totalPages,
        public readonly array $pages,
    ) {
    }
}
