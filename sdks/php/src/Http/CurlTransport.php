<?php

declare(strict_types=1);

namespace Pressjet\Http;

use Pressjet\Exception\ConnectionException;
use Pressjet\Exception\ResponseTooLargeException;
use Pressjet\Exception\TimeoutException;

/**
 * The default {@see Transport}, built on ext-curl.
 *
 * It keeps one curl handle so consecutive requests reuse the connection, never follows
 * redirects, speaks only HTTP and HTTPS, and stops reading once the body passes
 * `maxResponseBytes`.
 */
final class CurlTransport implements Transport
{
    private ?\CurlHandle $handle = null;

    public function send(Request $request): Response
    {
        if ($request->url === '' || $request->method === '') {
            throw new \InvalidArgumentException('A request needs a method and a URL');
        }

        $handle = $this->handle ??= curl_init();
        curl_reset($handle);

        $status = 0;
        $headers = [];
        $body = '';
        $tooLarge = false;

        $options = [
            CURLOPT_URL => $request->url,
            CURLOPT_CUSTOMREQUEST => $request->method,
            CURLOPT_HTTPHEADER => self::headerLines($request->headers),
            CURLOPT_TIMEOUT_MS => self::milliseconds($request->timeout),
            CURLOPT_CONNECTTIMEOUT_MS => self::milliseconds($request->timeout),
            CURLOPT_NOSIGNAL => true,
            CURLOPT_FOLLOWLOCATION => false,
            CURLOPT_PROTOCOLS => CURLPROTO_HTTP | CURLPROTO_HTTPS,
            CURLOPT_ENCODING => '',
            CURLOPT_HEADERFUNCTION => static function ($curl, string $line) use (&$status, &$headers): int {
                $trimmed = trim($line);

                if (preg_match('#^HTTP/\S+\s+(\d{3})#', $trimmed, $match) === 1) {
                    $status = (int) $match[1];
                    $headers = [];
                } elseif (str_contains($trimmed, ':')) {
                    [$name, $value] = explode(':', $trimmed, 2);
                    $name = strtolower(trim($name));
                    $value = trim($value);
                    $headers[$name] = isset($headers[$name]) ? $headers[$name] . ', ' . $value : $value;
                }

                return strlen($line);
            },
            CURLOPT_WRITEFUNCTION => static function ($curl, string $chunk) use (&$body, &$tooLarge, $request): int {
                if (strlen($body) + strlen($chunk) > $request->maxResponseBytes) {
                    $tooLarge = true;

                    return 0;
                }

                $body .= $chunk;

                return strlen($chunk);
            },
        ];

        if ($request->body !== null) {
            $options[CURLOPT_POSTFIELDS] = $request->body;
        } elseif ($request->method === 'GET') {
            $options[CURLOPT_HTTPGET] = true;
        }

        curl_setopt_array($handle, $options);
        $succeeded = curl_exec($handle);

        if ($tooLarge) {
            throw new ResponseTooLargeException($request->maxResponseBytes);
        }

        if ($succeeded === false) {
            $errno = curl_errno($handle);
            $message = sprintf('%s %s failed: %s', $request->method, $request->url, curl_error($handle));

            if ($errno === CURLE_OPERATION_TIMEDOUT) {
                throw new TimeoutException($message, $errno);
            }

            throw new ConnectionException($message, $errno);
        }

        return new Response($status, $headers, $body);
    }

    /**
     * @param array<string, string> $headers
     *
     * @return list<string>
     */
    private static function headerLines(array $headers): array
    {
        $lines = ['Expect:'];

        foreach ($headers as $name => $value) {
            $lines[] = $name . ': ' . $value;
        }

        return $lines;
    }

    private static function milliseconds(float $seconds): int
    {
        return max(1, (int) ceil($seconds * 1000));
    }
}
