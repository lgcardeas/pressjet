<?php

declare(strict_types=1);

namespace Pressjet;

/**
 * The root of a document: one or more pages. Pass it to {@see Client::generate()}.
 */
final class Document extends Node
{
    public const PROPERTIES = ['title', 'author'];

    /**
     * @param array<mixed> $properties `title` and `author`.
     * @param iterable<mixed> $pages {@see Page} nodes; nested lists are flattened.
     */
    public function __construct(array $properties = [], iterable $pages = [])
    {
        parent::__construct(
            'document',
            self::properties('document', $properties, self::PROPERTIES),
            self::children('document', $pages, [Page::class], false),
        );
    }
}
