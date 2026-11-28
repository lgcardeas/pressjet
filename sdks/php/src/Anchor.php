<?php

declare(strict_types=1);

namespace Pressjet;

/**
 * Where a node with an `id` was placed, in a report of {@see Client::check()}: the page it first
 * appears on and its box there.
 */
final class Anchor
{
    /**
     * @param string $id The node's `id`.
     * @param int $page Counting from 1.
     * @param float $x Points from the page's left edge.
     * @param float $y Points from the page's top edge.
     * @param float $width Points.
     * @param float $height Points.
     */
    public function __construct(
        public readonly string $id,
        public readonly int $page,
        public readonly float $x,
        public readonly float $y,
        public readonly float $width,
        public readonly float $height,
    ) {
    }
}
