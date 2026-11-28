<?php

declare(strict_types=1);

namespace Pressjet;

/**
 * The answer of {@see Client::check()}: what is wrong with a document's layout.
 */
final class Check
{
    /**
     * @param bool $ok True when no diagnostic is an error.
     * @param int $pageCount The pages the document renders to; 0 when it cannot be rendered.
     * @param list<CheckedPage> $pages
     * @param list<Diagnostic> $diagnostics At most 50.
     * @param int $dropped Problems found beyond the 50 listed.
     */
    public function __construct(
        public readonly bool $ok,
        public readonly int $pageCount,
        public readonly array $pages,
        public readonly array $diagnostics,
        public readonly int $dropped = 0,
    ) {
    }

    /**
     * @return list<Diagnostic> The diagnostics whose severity is `error`.
     */
    public function errors(): array
    {
        return array_values(array_filter(
            $this->diagnostics,
            static fn (Diagnostic $diagnostic): bool => $diagnostic->isError(),
        ));
    }
}
