<?php

declare(strict_types=1);

namespace Pressjet\Http;

/**
 * One HTTP attempt as the client hands it to a {@see Transport}.
 */
final class Request implements \JsonSerializable
{
    /**
     * @param string $method `GET` or `POST`.
     * @param string $url The absolute URL.
     * @param array<string, string> $headers Header names to values.
     * @param string|null $body The JSON body, or null for none.
     * @param float $timeout Seconds this attempt may take; what is left of the call's timeout.
     * @param int $maxResponseBytes The largest body the transport may read.
     */
    public function __construct(
        public readonly string $method,
        public readonly string $url,
        public readonly array $headers,
        public readonly ?string $body,
        public readonly float $timeout,
        public readonly int $maxResponseBytes,
    ) {
    }

    /** @return array{timeout: float, maxResponseBytes: int} */
    public function __debugInfo(): array
    {
        return ['timeout' => $this->timeout, 'maxResponseBytes' => $this->maxResponseBytes];
    }

    /** @return array{timeout: float, maxResponseBytes: int} */
    public function jsonSerialize(): array
    {
        return $this->__debugInfo();
    }
}
