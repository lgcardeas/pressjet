<?php

declare(strict_types=1);

namespace Pressjet\Tests\Unit;

use PHPUnit\Framework\TestCase;
use Pressjet\Node;

use function Pressjet\document;
use function Pressjet\image;
use function Pressjet\page;
use function Pressjet\pageNumber;
use function Pressjet\text;
use function Pressjet\view;

final class BuildersTest extends TestCase
{
    public function testEmptyPropertiesSerializeAsAnObject(): void
    {
        self::assertSame('{"type":"text","properties":{},"children":["Hi"]}', text([], 'Hi')->toJson());
        self::assertSame(
            '{"type":"view","properties":{"style":{}},"children":[]}',
            view(['style' => []])->toJson(),
        );
    }

    public function testNothingIsDroppedAndListsAreFlattened(): void
    {
        $paid = self::isPaid();
        $items = ['One', ['Two', null, ['Three']]];

        $paragraph = text([], $paid ? 'Paid' : null, false, $items, 4, 2.5);

        self::assertSame(['One', 'Two', 'Three', '4', '2.5'], $paragraph->children);
    }

    private static function isPaid(): bool
    {
        return random_int(0, 1) > 1;
    }

    public function testIteratorsAreFlattened(): void
    {
        $rows = (static function (): \Generator {
            yield text([], 'A');
            yield text([], 'B');
        })();

        $children = view([], $rows)->children;

        self::assertCount(2, $children);
        self::assertContainsOnlyInstancesOf(Node::class, $children);
    }

    public function testViewAcceptsKeepTogether(): void
    {
        self::assertSame(['keepTogether' => true], view(['keepTogether' => true])->properties);
    }

    public function testUnsetPropertiesAreOmitted(): void
    {
        $node = view(['fixed' => null, 'wrap' => false, 'style' => ['flex' => 1], 'break' => null]);

        self::assertSame('{"type":"view","properties":{"wrap":false,"style":{"flex":1}},"children":[]}', $node->toJson());
    }

    public function testUnknownStyleKeyThrows(): void
    {
        $this->expectException(\InvalidArgumentException::class);
        $this->expectExceptionMessage('Unknown style property "colour"');

        text(['style' => ['colour' => 'red']], 'x');
    }

    public function testUnknownPropertyThrows(): void
    {
        $this->expectException(\InvalidArgumentException::class);
        $this->expectExceptionMessage('Unknown page property "margin"');

        page(['margin' => 10]);
    }

    public function testStringsOutsideTextThrow(): void
    {
        $this->expectException(\InvalidArgumentException::class);
        $this->expectExceptionMessage('A view cannot hold a string');

        // @phpstan-ignore argument.type (a refused child is the point of the test)
        view([], 'loose text');
    }

    public function testWrongNodeThrows(): void
    {
        $this->expectException(\InvalidArgumentException::class);
        $this->expectExceptionMessage('A document cannot hold a view node');

        // @phpstan-ignore argument.type (a refused child is the point of the test)
        document([], view([]));
    }

    public function testImageBytesAreBase64Encoded(): void
    {
        self::assertSame(base64_encode("\x89PNG\x00\xff"), image(bytes: "\x89PNG\x00\xff")->properties['src']);
    }

    public function testImageSrcIsSentUnchanged(): void
    {
        $src = 'data:image/png;base64,AAAA';

        self::assertSame($src, image(src: $src)->properties['src']);
    }

    public function testImageNeedsExactlyOneSource(): void
    {
        $this->expectException(\InvalidArgumentException::class);

        image(src: 'AAAA', bytes: 'raw');
    }

    public function testPageNumberDefaults(): void
    {
        self::assertSame(
            '{"type":"text","properties":{"fixed":true,"pageNumberText":"{pageNumber} / {totalPages}"},"children":[]}',
            pageNumber()->toJson(),
        );
    }
}
