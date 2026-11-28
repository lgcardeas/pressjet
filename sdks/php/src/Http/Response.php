<?php

declare(strict_types=1);

namespace Pressjet\Http;

/**
 * A complete HTTP answer returned by a {@see Transport}.
 */
final class Response
{
    /** @var array<string, string> */
    public readonly array $headers;

    /**
     * @param int $status The HTTP status.
     * @param array<string, string> $headers Header names to values; names are matched without
     *                                       regard to case.
     * @param string $body The raw body.
     */
    public function __construct(
        public readonly int $status,
        array $headers,
        public readonly string $body,
    ) {
        $this->headers = array_change_key_case($headers, CASE_LOWER);
    }

    /**
     * The value of a header, or null when the answer does not have it.
     */
    public function header(string $name): ?string
    {
        return $this->headers[strtolower($name)] ?? null;
    }
}
