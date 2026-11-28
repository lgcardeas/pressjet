<?php

declare(strict_types=1);

namespace Pressjet\Exception;

/**
 * A successful answer did not have the shape the API promises (for example, invalid JSON).
 */
class UnexpectedResponseException extends PressjetException
{
}
