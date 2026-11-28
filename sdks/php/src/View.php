<?php

declare(strict_types=1);

namespace Pressjet;

/**
 * A flexbox container, like a div.
 */
final class View extends Node
{
    public const PROPERTIES = [
        'style',
        'fixed',
        'wrap',
        'break',
        'keepTogether',
        'keepWithNext',
        'role',
        'level',
        'alt',
        'id',
    ];

    /**
     * @param array<mixed> $properties
     * @param iterable<mixed> $children {@see View}, {@see Text} and {@see Image} nodes.
     */
    public function __construct(array $properties = [], iterable $children = [])
    {
        parent::__construct(
            'view',
            self::properties('view', $properties, self::PROPERTIES),
            self::children('view', $children, [View::class, Text::class, Image::class], false),
        );
    }
}
