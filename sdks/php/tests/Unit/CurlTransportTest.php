<?php

declare(strict_types=1);

namespace Pressjet\Tests\Unit;

use PHPUnit\Framework\TestCase;
use Pressjet\Exception\ConnectionException;
use Pressjet\Tests\Support\RecordingClient;

final class CurlTransportTest extends TestCase
{
    public function testRefusedConnectionIsRetriedThenThrown(): void
    {
        $client = new RecordingClient(apiKey: 'pj_sk_test', baseUrl: 'http://127.0.0.1:9', timeout: 10.0);

        try {
            $client->health();
            self::fail('Expected a ConnectionException');
        } catch (ConnectionException $error) {
            self::assertSame(CURLE_COULDNT_CONNECT, $error->getCode());
            self::assertStringContainsString('GET http://127.0.0.1:9/health failed', $error->getMessage());
        }

        self::assertCount(2, $client->sleeps);
    }
}
