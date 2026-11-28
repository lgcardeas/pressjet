<?php

declare(strict_types=1);

namespace Pressjet\Exception;

/**
 * The base of every error the SDK throws while talking to a server.
 *
 * Catch it to handle refusals, connection failures, timeouts and malformed answers alike.
 * Mistakes in the caller's own input (an unknown style key, say) throw
 * {@see \InvalidArgumentException} instead.
 */
class PressjetException extends \RuntimeException
{
}
