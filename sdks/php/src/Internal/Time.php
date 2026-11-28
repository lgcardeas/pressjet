<?php

declare(strict_types=1);

namespace Pressjet\Internal;

/**
 * @internal
 */
final class Time
{
    private function __construct()
    {
    }

    /**
     * RFC 3339 in UTC, with milliseconds only when they are not zero.
     */
    public static function rfc3339(\DateTimeInterface $time): string
    {
        $utc = \DateTimeImmutable::createFromInterface($time)->setTimezone(new \DateTimeZone('UTC'));
        $format = $utc->format('v') === '000' ? 'Y-m-d\TH:i:s\Z' : 'Y-m-d\TH:i:s.v\Z';

        return $utc->format($format);
    }
}
