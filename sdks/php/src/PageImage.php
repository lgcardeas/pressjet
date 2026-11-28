<?php

declare(strict_types=1);

namespace Pressjet;

/**
 * One rendered page as a PNG.
 */
final class PageImage
{
    /**
     * @param int $pageNumber Counting from 1.
     * @param int $width Pixels.
     * @param int $height Pixels.
     * @param string $png The PNG file contents.
     */
    public function __construct(
        public readonly int $pageNumber,
        public readonly int $width,
        public readonly int $height,
        public readonly string $png,
    ) {
    }
}
