<?php

declare(strict_types=1);

namespace Pressjet;

/**
 * The answer of {@see Client::verify()}: what a scanned verification code says, and whether it
 * holds. Fields the code does not carry are null.
 */
final class Verification
{
    /**
     * @param bool $valid False when the text is not a verification code, names a page outside
     *                    its document, or the signature or the document contradicts it. A code
     *                    whose signature is `absent` or `unchecked` and that was not compared
     *                    with a document proves only that it is well formed.
     * @param string|null $reason Why the text is not a verification code.
     * @param string|null $id The document's reference, such as a contract number.
     * @param string|null $digest The first 16 bytes of the SHA-256 of the canonical source,
     *                            base64url.
     * @param int|null $page The page the code was printed on, counting from 1.
     * @param int|null $totalPages The document's page count.
     * @param 'valid'|'invalid'|'unchecked'|'absent'|null $signature `unchecked` when the code
     *                                                               is signed but no public key
     *                                                               is known; `absent` when it
     *                                                               carries no signature.
     * @param bool|null $documentMatches Whether the code was printed from exactly the `layout`
     *                                   sent; null when none was sent.
     */
    public function __construct(
        public readonly bool $valid,
        public readonly ?string $reason = null,
        public readonly ?string $id = null,
        public readonly ?string $digest = null,
        public readonly ?int $page = null,
        public readonly ?int $totalPages = null,
        public readonly ?string $signature = null,
        public readonly ?bool $documentMatches = null,
    ) {
    }
}
