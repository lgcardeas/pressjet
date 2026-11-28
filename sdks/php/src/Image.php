<?php

declare(strict_types=1);

namespace Pressjet;

/**
 * A PNG or JPEG image, never split across pages and never fetched from a network.
 */
final class Image extends Node
{
    /**
     * Give exactly one source.
     *
     * @param string|null $src Base64 or a `data:` URL, sent unchanged.
     * @param string|null $bytes The raw PNG or JPEG file contents, base64-encoded by the SDK.
     * @param array<mixed>|null $style
     */
    public function __construct(
        ?string $src = null,
        ?string $bytes = null,
        ?array $style = null,
        ?bool $fixed = null,
        ?bool $wrap = null,
        ?bool $break = null,
    ) {
        if (($src === null) === ($bytes === null)) {
            throw new \InvalidArgumentException(
                'An image needs exactly one source: src (base64 or a data: URL) or bytes (raw file contents)',
            );
        }

        parent::__construct(
            'image',
            self::properties('image', [
                'src' => $src ?? base64_encode((string) $bytes),
                'style' => $style,
                'fixed' => $fixed,
                'wrap' => $wrap,
                'break' => $break,
            ], ['src', 'style', 'fixed', 'wrap', 'break']),
            [],
        );
    }
}
