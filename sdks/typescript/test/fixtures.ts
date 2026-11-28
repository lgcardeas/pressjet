import { readFileSync } from "node:fs";

const specDirectory = new URL("../../../spec/", import.meta.url);

/** Reads a file of the repository's `spec/fixtures`. */
export function readFixtureBytes(name: string): Uint8Array {
  return new Uint8Array(readFileSync(new URL(`fixtures/${name}`, specDirectory)));
}

/** Parses a JSON fixture of the repository's `spec/fixtures`. */
export function readFixtureJson(name: string): unknown {
  return JSON.parse(readFileSync(new URL(`fixtures/${name}`, specDirectory), "utf8"));
}

/** The base64 PNG the invoice fixture embeds, decoded to bytes by Node itself. */
export const INVOICE_PNG_BASE64 =
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg==";

/** The PNG bytes of {@link INVOICE_PNG_BASE64}. */
export const INVOICE_PNG = new Uint8Array(Buffer.from(INVOICE_PNG_BASE64, "base64"));
