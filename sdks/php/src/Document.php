<?php

declare(strict_types=1);

namespace Pressjet;

use Pressjet\Internal\Time;

/**
 * The root of a document: one or more pages. Pass it to {@see Client::generate()}.
 */
final class Document extends Node
{
    public const PROPERTIES = ['title', 'author', 'lang', 'created', 'conformance'];

    /**
     * @param array<mixed> $properties `title`, `author`, `lang` (a language tag such as `en`),
     *                                 `created` (ISO 8601, or a {@see \DateTimeInterface} sent as
     *                                 RFC 3339 in UTC) and `conformance` (`pdf-a-2b`, `pdf-ua-1`
     *                                 or a list of them).
     * @param iterable<mixed> $pages {@see Page} nodes; nested lists are flattened.
     */
    public function __construct(array $properties = [], iterable $pages = [])
    {
        if (($properties['created'] ?? null) instanceof \DateTimeInterface) {
            $properties['created'] = Time::rfc3339($properties['created']);
        }

        parent::__construct(
            'document',
            self::properties('document', $properties, self::PROPERTIES),
            self::children('document', $pages, [Page::class], false),
        );
    }
}
