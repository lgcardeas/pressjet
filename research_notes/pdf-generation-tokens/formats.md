# Document representation and template expansion

## What the model needs to describe

A declarative template can describe a row or page once. The app already owns the records and can insert values into the corresponding fields. Three existing specifications illustrate the design choices.

- Mustache's conformance cases exercise list iteration with a context per item. They also cover lookups in outer contexts and cases where an absent value produces empty output. [Mustache section tests](https://raw.githubusercontent.com/mustache/spec/master/specs/sections.yml)
- XSLT evaluates the body of `xsl:for-each` once per item and concatenates the results in order. Its general selection language shows that iteration semantics can be specified independently of the document vocabulary. [W3C XSLT 3.0, section 7.1](https://www.w3.org/TR/xslt-30/#for-each)
- JSON arrays are ordered and may contain values of different types. A positional representation can preserve node names and child order using ordinary JSON parsers. [RFC 8259, section 5](https://www.rfc-editor.org/rfc/rfc8259#section-5)

Using JSON for both authoring and the native document reduces parser requirements. Compact tuples avoid repeating object keys. The larger saving on data-driven documents comes from describing the layout once and leaving the records in the app. Rejecting missing fields catches renamed columns before export and distinguishes a missing binding from an intentionally empty cell. Token and PDF measurements for these choices come from the Pressjet experiments. [Format and payload benchmark](../../bench/agents/tokens/README.md)

## Integration and bounds

The `pressjet/template` export exposes `expandTemplate(template, data)` and returns the native document consumed by the existing renderer, checker and previewer. Version 1 supports node arrays, native properties, scalar text fields, locally bound PNG/JPEG images and record iteration. It looks up exact own-property names, preserves record order, treats instruction-like strings as data, and validates the bodies of empty loops. [Implementation](../../sdks/typescript/src/template.ts)

Each phase allows 500,000 visits, with a nesting limit of 32 levels. The aggregate text and property budget is 16 Mi UTF-16 code units. A text fragment is limited to 100,000 units. The native renderer enforces its own limits. The authoring module has no Node imports. The `pressjet/local` module runs the local binary. [Expander](../../sdks/typescript/src/template.ts) · [Native limits](../../crates/pressjet-engine/src/limits.rs) · [SDK example](../../sdks/typescript/README.md)

With a fixed template and data contract, the same model reply can describe one or 200 pages of records. Local work and memory grow with the expanded tree. Apps can pass formatted amounts and identifiers as strings to retain separators and leading zeros. If the model must interpret every record, it must still read the data. Two hundred pages of new prose also require the content to be supplied or generated. [Application guide](../../docs/agents/templates.md)

## Reliability checks

The nine template-specific SDK tests passed, alongside formatting, static checks and ESM/CommonJS builds. A conformance test reproduces the canonical invoice fixture with document and page properties, views, images, text and page numbers in order. Another test compares the PDF bytes from a bound PNG with those from the native builder supplied with the same bytes. Further cases cover zero values, instruction-like data, missing fields, inherited properties, accessors, nested and empty loops, size and depth, image references and invalid hierarchy. [Template tests](../../sdks/typescript/test/template.test.ts) · [Native invoice fixture](../../spec/fixtures/invoice.document.json)

From `sdks/typescript`, run `pnpm lint`, `PRESSJET_TEST_BINARY="$PWD/../../target/static/release/pressjet" pnpm exec vitest run test/template.test.ts` and `pnpm build`. Producing the same canonical tree reuses the engine's layout validation. Model error rates, the effects of conversational repair and end-to-end latency require separate measurements. [SDK scripts](../../sdks/typescript/package.json) · [Live trials](../../bench/agents/template-trials/README.md)
