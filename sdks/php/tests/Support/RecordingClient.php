<?php

declare(strict_types=1);

namespace Pressjet\Tests\Support;

use Pressjet\Client;

/**
 * A client that records its retry waits instead of sleeping.
 */
final class RecordingClient extends Client
{
    /** @var list<float> */
    public array $sleeps = [];

    protected function sleep(float $seconds): void
    {
        $this->sleeps[] = $seconds;
    }
}
