<?php

declare(strict_types=1);

namespace Pressjet;

/**
 * One page of a document checked by {@see Client::check()}.
 */
final class CheckedPage
{
    /**
     * @param int $number Counting from 1.
     * @param float $width Points.
     * @param float $height Points.
     * @param float $filled The share of the page's content height its flowing content reaches,
     *                      from 0 to 1.
     */
    public function __construct(
        public readonly int $number,
        public readonly float $width,
        public readonly float $height,
        public readonly float $filled,
    ) {
    }
}
