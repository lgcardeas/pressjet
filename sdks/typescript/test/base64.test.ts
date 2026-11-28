import { describe, expect, it } from "vitest";
import { decodeBase64, decodeBase64Portable, encodeBase64, encodeBase64Portable } from "../src/base64.js";

describe("base64", () => {
  it("matches Node's standard padded base64 for every length remainder", () => {
    for (const length of [0, 1, 2, 3, 4, 5, 255, 256, 257, 10_000, 10_001, 10_002]) {
      const bytes = new Uint8Array(length).map((_, index) => (index * 37 + 11) % 256);
      const expected = Buffer.from(bytes).toString("base64");
      expect(encodeBase64Portable(bytes)).toBe(expected);
      expect(encodeBase64(bytes)).toBe(expected);
      expect(decodeBase64Portable(expected)).toEqual(bytes);
      expect(decodeBase64(expected)).toEqual(bytes);
    }
  });

  it("encodes a view over part of a buffer", () => {
    const whole = new Uint8Array([0, 1, 2, 3, 4]);
    expect(encodeBase64(whole.subarray(1, 4))).toBe("AQID");
  });

  it("decodes data URLs and refuses invalid text", () => {
    expect(decodeBase64("data:image/png;base64,AQID")).toEqual(new Uint8Array([1, 2, 3]));
    expect(() => decodeBase64("not base64!")).toThrow(TypeError);
  });
});
