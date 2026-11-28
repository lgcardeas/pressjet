/**
 * Standard padded base64 without depending on Node. Uses `Buffer` when the runtime has it, only
 * because it is faster.
 *
 * @module
 */

import type { BinaryInput } from "./types.js";

const ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
const DATA_URL_BASE64 = /^data:[^,]*;base64,/i;

interface BufferValue {
  toString(encoding: "base64"): string;
  buffer: ArrayBufferLike;
  byteOffset: number;
  byteLength: number;
}

interface BufferConstructorLike {
  from(data: ArrayBufferLike, byteOffset: number, length: number): BufferValue;
  from(data: string, encoding: "base64"): BufferValue;
}

function isBufferConstructor(value: unknown): value is BufferConstructorLike {
  return typeof value === "function" && "from" in value && typeof value.from === "function";
}

const nodeBuffer: unknown = Reflect.get(globalThis, "Buffer");
const fastBuffer = isBufferConstructor(nodeBuffer) ? nodeBuffer : undefined;

const DECODE_TABLE = new Int16Array(128).fill(-1);
for (let index = 0; index < ALPHABET.length; index += 1) {
  DECODE_TABLE[ALPHABET.charCodeAt(index)] = index;
}

/** Encodes bytes as standard padded base64. */
export function encodeBase64(bytes: Uint8Array): string {
  if (fastBuffer) {
    return fastBuffer.from(bytes.buffer, bytes.byteOffset, bytes.byteLength).toString("base64");
  }
  return encodeBase64Portable(bytes);
}

/** Encodes bytes as standard padded base64 using only the language. Exposed for tests. */
export function encodeBase64Portable(bytes: Uint8Array): string {
  const parts: string[] = [];
  let chunk = "";
  const fullGroups = bytes.length - (bytes.length % 3);
  for (let index = 0; index < fullGroups; index += 3) {
    const group = (bytes[index]! << 16) | (bytes[index + 1]! << 8) | bytes[index + 2]!;
    chunk +=
      ALPHABET[(group >> 18) & 63]! +
      ALPHABET[(group >> 12) & 63]! +
      ALPHABET[(group >> 6) & 63]! +
      ALPHABET[group & 63]!;
    if (chunk.length >= 8192) {
      parts.push(chunk);
      chunk = "";
    }
  }
  const remaining = bytes.length - fullGroups;
  if (remaining === 1) {
    const group = bytes[fullGroups]! << 16;
    chunk += `${ALPHABET[(group >> 18) & 63]}${ALPHABET[(group >> 12) & 63]}==`;
  } else if (remaining === 2) {
    const group = (bytes[fullGroups]! << 16) | (bytes[fullGroups + 1]! << 8);
    chunk += `${ALPHABET[(group >> 18) & 63]}${ALPHABET[(group >> 12) & 63]}${ALPHABET[(group >> 6) & 63]}=`;
  }
  parts.push(chunk);
  return parts.join("");
}

/**
 * Decodes standard base64, or the payload of a `data:<type>;base64,` URL, into bytes.
 *
 * @throws {TypeError} When the text is not valid base64.
 */
export function decodeBase64(text: string): Uint8Array {
  const payload = text.replace(DATA_URL_BASE64, "").replace(/\s+/g, "");
  if (payload.length % 4 === 1 || !/^[A-Za-z0-9+/]*={0,2}$/.test(payload)) {
    throw new TypeError("Invalid base64 text");
  }
  if (fastBuffer) {
    const decoded = fastBuffer.from(payload, "base64");
    return new Uint8Array(decoded.buffer, decoded.byteOffset, decoded.byteLength);
  }
  return decodeBase64Portable(payload);
}

/** Decodes validated base64 without a data URL prefix, using only the language. Exposed for tests. */
export function decodeBase64Portable(payload: string): Uint8Array {
  const unpadded = payload.replace(/=+$/, "");
  const output = new Uint8Array(Math.floor((unpadded.length * 3) / 4));
  let accumulator = 0;
  let bits = 0;
  let written = 0;
  for (let index = 0; index < unpadded.length; index += 1) {
    accumulator = ((accumulator << 6) | DECODE_TABLE[unpadded.charCodeAt(index)]!) & 0xffffff;
    bits += 6;
    if (bits >= 8) {
      bits -= 8;
      output[written] = (accumulator >> bits) & 255;
      written += 1;
    }
  }
  return output;
}

/** Turns binary input into the base64 text the API expects. Strings pass through unchanged. */
export function toBase64Input(input: BinaryInput): string {
  if (typeof input === "string") {
    return input;
  }
  return encodeBase64(input instanceof Uint8Array ? input : new Uint8Array(input));
}
