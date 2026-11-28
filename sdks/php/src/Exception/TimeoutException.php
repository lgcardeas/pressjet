<?php

declare(strict_types=1);

namespace Pressjet\Exception;

/**
 * The request, including its retries, did not finish within the timeout.
 *
 * `getPrevious()` holds the last failure seen before the time ran out, when there was one.
 */
class TimeoutException extends PressjetException
{
}
