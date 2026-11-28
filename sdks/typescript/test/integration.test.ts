import { ErrorCode, Pressjet, PressjetError, type Flow } from "pressjet";
import { describe, expect, it } from "vitest";
import { readFixtureJson } from "./fixtures.js";
import { buildInvoice } from "./invoice.js";

const url = process.env.PRESSJET_TEST_URL;
const apiKey = process.env.PRESSJET_TEST_API_KEY;
const PNG_SIGNATURE = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];

function startsWithPdf(bytes: Uint8Array): boolean {
  return new TextDecoder().decode(bytes.subarray(0, 5)) === "%PDF-";
}

function isFlow(value: unknown): value is Flow {
  return (
    typeof value === "object" &&
    value !== null &&
    "page" in value &&
    "defaults" in value &&
    "commands" in value
  );
}

describe.skipIf(!url || !apiKey)("integration", () => {
  const pressjet = new Pressjet({ baseUrl: url, apiKey });
  const flow = readFixtureJson("terms.flow.json");
  if (!isFlow(flow)) throw new Error("terms.flow.json is not a flow");

  it("generates the invoice fixture", async () => {
    expect(startsWithPdf(await pressjet.generate(buildInvoice()))).toBe(true);
  });

  it("previews with PNG bytes per page", async () => {
    const preview = await pressjet.preview(buildInvoice(), { scale: 0.5 });
    expect(startsWithPdf(preview.pdf)).toBe(true);
    expect(preview.totalPages).toBeGreaterThanOrEqual(2);
    expect(preview.pages).toHaveLength(preview.totalPages);
    for (const image of preview.pages) {
      expect([...image.png.subarray(0, 8)]).toEqual(PNG_SIGNATURE);
      expect(image.width).toBeGreaterThan(0);
    }
  });

  it("checks a document against the conformance report", async () => {
    expect((await pressjet.check(buildInvoice())).ok).toBe(true);
    const { dropped, ...report } = await pressjet.check(readFixtureJson("defects.document.json"));
    expect(dropped).toBe(0);
    expect(report).toEqual(readFixtureJson("defects.report.json"));
  });

  it("draws the terms flow, merges and rasterizes", async () => {
    const terms = await pressjet.draw(flow);
    expect(startsWithPdf(terms)).toBe(true);
    const invoice = await pressjet.generate(buildInvoice());
    const withAppendix = await pressjet.draw(flow, [invoice]);
    expect(startsWithPdf(withAppendix)).toBe(true);
    const merged = await pressjet.merge([invoice, terms]);
    expect(startsWithPdf(merged)).toBe(true);
    const raster = await pressjet.rasterize(merged, { scale: 0.25, maximumPages: 1 });
    expect(raster.totalPages).toBe(4);
    expect(raster.pages).toHaveLength(1);
    expect([...(raster.pages[0]?.png.subarray(0, 8) ?? [])]).toEqual(PNG_SIGNATURE);
  });

  it("signs with a Date signing time", async () => {
    const pdf = await pressjet.generate(buildInvoice());
    const signed = await pressjet.sign(pdf, {
      name: "Pressjet SDK",
      reason: "Integration test",
      signingTime: new Date(),
    });
    expect(startsWithPdf(signed)).toBe(true);
    expect(signed.byteLength).toBeGreaterThan(pdf.byteLength);
  });

  it("reports info and health", async () => {
    const info = await pressjet.info();
    expect(info.name).toBe("pressjet");
    expect(info.operations).toContain("generate");
    const health = await pressjet.health();
    expect(health.status).toBe("ok");
  });

  it("refuses an invalid document with a JSON Pointer", async () => {
    const invoice = buildInvoice();
    const broken = { ...invoice, children: [{ ...invoice.children[0], children: [{ type: "table" }] }] };
    const error = await pressjet
      .generate(JSON.parse(JSON.stringify(broken)))
      .catch((caught: unknown) => caught);
    expect(error).toBeInstanceOf(PressjetError);
    expect(error).toMatchObject({ code: ErrorCode.InvalidDocument, status: 422 });
    expect(error instanceof PressjetError ? error.detail : "").toContain("/children/");
  });

  it("refuses a wrong key", async () => {
    const stranger = new Pressjet({ baseUrl: url, apiKey: "pj_sk_wrong_0000000000000000000000000000" });
    const error = await stranger.generate(buildInvoice()).catch((caught: unknown) => caught);
    expect(error).toBeInstanceOf(PressjetError);
    expect(error).toMatchObject({ code: ErrorCode.Unauthorized, status: 401 });
    expect(error instanceof PressjetError ? error.requestId : "").not.toBe("");
  });
});
