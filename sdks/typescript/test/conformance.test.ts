import { describe, expect, it } from "vitest";
import { readFixtureJson } from "./fixtures.js";
import { buildInvoice } from "./invoice.js";
import { buildVerified } from "./verified.js";

describe("conformance", () => {
  const fixture = readFixtureJson("invoice.document.json");

  it("builds the invoice fixture with the builders", () => {
    expect(buildInvoice()).toStrictEqual(fixture);
  });

  it("serializes to the same JSON text as the fixture", () => {
    expect(JSON.stringify(buildInvoice())).toBe(JSON.stringify(fixture));
  });

  it("builds the verified fixture, with barcodes and a verification code, with the builders", () => {
    const verified = readFixtureJson("verified.document.json");
    expect(buildVerified()).toStrictEqual(verified);
    expect(JSON.stringify(buildVerified())).toBe(JSON.stringify(verified));
  });
});
