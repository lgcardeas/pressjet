<?php

declare(strict_types=1);

namespace Pressjet\Http;

use Pressjet\Exception\ConnectionException;
use Pressjet\Exception\ResponseTooLargeException;
use Pressjet\Exception\TimeoutException;

/**
 * Sends one HTTP request and returns the answer, whatever its status.
 *
 * The client owns retries, errors and decoding; a transport only moves bytes. Implement it to
 * route requests through another HTTP stack (a PSR-18 client, for example) and pass it as
 * `new Client(transport: ...)`.
 */
interface Transport
{
    /**
     * @throws ConnectionException When no complete answer arrived; the client retries it.
     * @throws TimeoutException When `$request->timeout` passed.
     * @throws ResponseTooLargeException When the body exceeds `$request->maxResponseBytes`.
     */
    public function send(Request $request): Response;
}
