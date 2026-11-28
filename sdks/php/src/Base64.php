<?php

declare(strict_types=1);

namespace Pressjet;

/**
 * Binary content that is already base64 (standard alphabet, padded) or a `data:` URL.
 *
 * Client methods treat a plain PHP string as raw bytes and base64-encode it. Wrap a value in
 * `Base64` to send it unchanged instead:
 *
 * ```php
 * $client->merge([$pdfBytes, new Base64($pdfAsBase64)]);
 * ```
 */
final class Base64
{
    /**
     * @param string $value Base64 or a `data:<type>;base64,` URL.
     */
    public function __construct(public readonly string $value)
    {
    }

    /**
     * Encodes raw bytes.
     */
    public static function encode(string $bytes): self
    {
        return new self(base64_encode($bytes));
    }

    /**
     * The wire value for a binary input: raw bytes are encoded, `Base64` values pass through.
     */
    public static function of(string|self $input): string
    {
        return $input instanceof self ? $input->value : base64_encode($input);
    }
}
