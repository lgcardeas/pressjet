<?php

declare(strict_types=1);

namespace Pressjet;

use Pressjet\Internal\Time;

/**
 * A flow (`spec/flow.schema.json`): commands drawn top to bottom on fixed pages, for long plain
 * text such as terms or logs. Pass it to {@see Client::draw()}.
 *
 * ```php
 * $flow = new Flow(
 *     page: ['width' => 612, 'height' => 792, 'margin' => 48],
 *     defaults: ['size' => 11, 'gap' => 6],
 *     commands: [Flow::text('Terms of service', font: 'bold', size: 16), Flow::pageBreak()],
 * );
 * ```
 *
 * @phpstan-type FlowCommand array<string, mixed>
 * @phpstan-type FlowColor array{int|float, int|float, int|float}
 */
final class Flow implements \JsonSerializable
{
    /**
     * @param array{width: int|float, height: int|float, margin: int|float} $page Points.
     * @param array{size: int|float, gap: int|float, color?: FlowColor, keepTogether?: bool} $defaults
     * @param list<FlowCommand> $commands Built with {@see self::text()}, {@see self::space()},
     *                                    {@see self::reserve()}, {@see self::pageBreak()} and
     *                                    {@see self::image()}.
     * @param array{text: string, x: int|float, y: int|float, size: int|float, color: FlowColor}|null $footer
     *        Drawn on every page; `{pageNumber}` and `{totalPages}` are filled in.
     */
    public function __construct(
        public readonly array $page,
        public readonly array $defaults,
        public readonly array $commands = [],
        public readonly ?string $title = null,
        public readonly ?\DateTimeInterface $creationDate = null,
        public readonly ?array $footer = null,
    ) {
    }

    /**
     * A paragraph that wraps and breaks across pages.
     *
     * @param 'regular'|'bold'|null $font
     *
     * @return FlowCommand
     */
    public static function text(
        string $text,
        ?string $font = null,
        int|float|null $size = null,
        int|float|null $gap = null,
    ): array {
        return self::command(['type' => 'text', 'text' => $text, 'font' => $font, 'size' => $size, 'gap' => $gap]);
    }

    /**
     * Moves down by `amount` points.
     *
     * @return FlowCommand
     */
    public static function space(int|float $amount): array
    {
        return ['type' => 'space', 'amount' => $amount];
    }

    /**
     * Starts a new page unless `amount` points are left on this one.
     *
     * @return FlowCommand
     */
    public static function reserve(int|float $amount): array
    {
        return ['type' => 'reserve', 'amount' => $amount];
    }

    /**
     * Starts a new page.
     *
     * @return FlowCommand
     */
    public static function pageBreak(): array
    {
        return ['type' => 'page'];
    }

    /**
     * An image. Give exactly one source: `bytes` (raw file contents, base64-encoded by the SDK)
     * or `src` (base64 or a `data:` URL, sent unchanged).
     *
     * @return FlowCommand
     */
    public static function image(
        ?string $src = null,
        ?string $bytes = null,
        int|float|null $maximumHeight = null,
        int|float|null $gapBefore = null,
        int|float|null $gapAfter = null,
    ): array {
        if (($src === null) === ($bytes === null)) {
            throw new \InvalidArgumentException(
                'A flow image needs exactly one source: src (base64 or a data: URL) or bytes (raw file contents)',
            );
        }

        return self::command([
            'type' => 'image',
            'src' => $src ?? base64_encode((string) $bytes),
            'maximumHeight' => $maximumHeight,
            'gapBefore' => $gapBefore,
            'gapAfter' => $gapAfter,
        ]);
    }

    /**
     * @return array<string, mixed>
     */
    public function jsonSerialize(): array
    {
        $flow = [
            'page' => (object) $this->page,
            'defaults' => (object) $this->defaults,
            'commands' => array_map(static fn (array $command): object => (object) $command, $this->commands),
        ];

        if ($this->title !== null) {
            $flow['title'] = $this->title;
        }

        if ($this->creationDate !== null) {
            $flow['creationDate'] = Time::rfc3339($this->creationDate);
        }

        if ($this->footer !== null) {
            $flow['footer'] = (object) $this->footer;
        }

        return $flow;
    }

    /**
     * @param array<string, mixed> $command
     *
     * @return FlowCommand
     */
    private static function command(array $command): array
    {
        return array_filter($command, static fn (mixed $value): bool => $value !== null);
    }
}
