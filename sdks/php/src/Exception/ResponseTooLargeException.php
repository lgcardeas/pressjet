<?php

declare(strict_types=1);

namespace Pressjet\Exception;

/**
 * The answer was larger than `maxResponseBytes`; it was dropped instead of filling memory.
 */
class ResponseTooLargeException extends PressjetException
{
    public function __construct(public readonly int $maxResponseBytes, ?\Throwable $previous = null)
    {
        parent::__construct(
            sprintf('The response is larger than maxResponseBytes (%d bytes)', $maxResponseBytes),
            0,
            $previous,
        );
    }
}
