import { describe, expect, it } from "vitest";
import { readFixtureJson } from "./fixtures.js";
import { buildInvoice } from "./invoice.js";

describe("conformance", () => {
  const fixture = readFixtureJson("invoice.document.json");

  it("builds the invoice fixture with the builders", () => {
    expect(buildInvoice()).toStrictEqual(fixture);
  });

  it("serializes to the same JSON text as the fixture", () => {
    expect(JSON.stringify(buildInvoice())).toBe(JSON.stringify(fixture));
  });
});
