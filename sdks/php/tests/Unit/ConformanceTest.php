<?php

declare(strict_types=1);

namespace Pressjet\Tests\Unit;

use PHPUnit\Framework\TestCase;
use Pressjet\Style;
use Pressjet\Tests\Support\Fixtures;

final class ConformanceTest extends TestCase
{
    public function testInvoiceBuildsTheFixture(): void
    {
        $built = json_decode(Fixtures::invoice()->toJson(), false, 512, JSON_THROW_ON_ERROR);

        self::assertEquals(Fixtures::json('invoice.document.json'), $built);
    }

    public function testTermsFlowBuildsTheFixture(): void
    {
        $built = json_decode(json_encode(Fixtures::terms(), JSON_THROW_ON_ERROR), false, 512, JSON_THROW_ON_ERROR);

        self::assertEquals(Fixtures::json('terms.flow.json'), $built);
    }

    public function testStyleKeysMatchTheSchema(): void
    {
        $schema = Fixtures::json('../document.schema.json');
        self::assertInstanceOf(\stdClass::class, $schema);
        $definitions = $schema->{'$defs'};
        self::assertInstanceOf(\stdClass::class, $definitions);
        $style = $definitions->style;
        self::assertInstanceOf(\stdClass::class, $style);
        $properties = $style->properties;
        self::assertInstanceOf(\stdClass::class, $properties);

        $keys = array_keys(get_object_vars($properties));

        self::assertSame($keys, Style::KEYS);
    }

    /**
     * Every builder documents the full style shape, so PHPStan and editors check style keys.
     */
    public function testEveryBuilderDocumentsEveryStyleKey(): void
    {
        foreach (['page', 'view', 'text', 'image', 'pageNumber'] as $builder) {
            $doc = (string) (new \ReflectionFunction('Pressjet\\' . $builder))->getDocComment();

            foreach (Style::KEYS as $key) {
                self::assertStringContainsString(' ' . $key . '?:', $doc, sprintf('%s() is missing %s', $builder, $key));
            }
        }

        $doc = (string) (new \ReflectionClass(Style::class))->getDocComment();

        foreach (Style::KEYS as $key) {
            self::assertStringContainsString(' ' . $key . '?:', $doc);
        }
    }
}
