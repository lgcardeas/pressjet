<?php

declare(strict_types=1);

namespace Pressjet;

/**
 * Per-call overrides, passed as the last argument of any {@see Client} method.
 */
final class RequestOptions
{
    /**
     * @param float|null $timeout Seconds for this call including retries; null keeps the
     *                            client's timeout.
     * @param array<string, string> $headers Extra headers for this call; they win over the
     *                                       client's headers of the same name.
     */
    public function __construct(
        public readonly ?float $timeout = null,
        public readonly array $headers = [],
    ) {
    }
}
