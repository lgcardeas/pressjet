<?php

declare(strict_types=1);

namespace Pressjet\Tests\Support;

use Pressjet\Http\Request;
use Pressjet\Http\Response;
use Pressjet\Http\Transport;

/**
 * Answers requests from a queue of responses or exceptions, recording every request.
 */
final class FakeTransport implements Transport
{
    /** @var list<Request> */
    public array $requests = [];

    /** @var list<Response|\Throwable> */
    private array $answers;

    public function __construct(Response|\Throwable ...$answers)
    {
        $this->answers = array_values($answers);
    }

    public function send(Request $request): Response
    {
        $this->requests[] = $request;
        $answer = array_shift($this->answers);

        if ($answer === null) {
            throw new \LogicException('The fake transport has no answer left');
        }

        if ($answer instanceof \Throwable) {
            throw $answer;
        }

        return $answer;
    }

    /**
     * @return array<mixed>
     */
    public function body(int $index = 0): array
    {
        $body = $this->requests[$index]->body ?? 'null';
        $decoded = json_decode($body, true, 64, JSON_THROW_ON_ERROR);

        return is_array($decoded) ? $decoded : [];
    }
}
