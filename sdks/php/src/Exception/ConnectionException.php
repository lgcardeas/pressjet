<?php

declare(strict_types=1);

namespace Pressjet\Exception;

/**
 * The server could not be reached, or the connection broke before a full answer arrived.
 *
 * The SDK retries these up to `maxRetries` times before throwing. `getCode()` holds the
 * transport's error number (a curl error code for the built-in transport) and `getPrevious()`
 * the underlying exception when there is one.
 */
class ConnectionException extends PressjetException
{
}
