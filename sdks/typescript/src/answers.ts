/**
 * Narrowing of JSON answers into typed results.
 *
 * @module
 */

import { decodeBase64 } from "./base64.js";
import type {
  HealthResult,
  PageImage,
  PreviewResult,
  RasterResult,
  ServerInfo,
  ServerLimits,
} from "./types.js";

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function unexpected(what: string, requestId: string): TypeError {
  return new TypeError(`Unexpected answer from Pressjet: ${what} (request ${requestId})`);
}

function numberField(record: Record<string, unknown>, key: string, requestId: string): number {
  const value = record[key];
  if (typeof value !== "number") {
    throw unexpected(`"${key}" is not a number`, requestId);
  }
  return value;
}

function stringField(record: Record<string, unknown>, key: string, requestId: string): string {
  const value = record[key];
  if (typeof value !== "string") {
    throw unexpected(`"${key}" is not a string`, requestId);
  }
  return value;
}

function optionalNumber(value: unknown): number | undefined {
  return typeof value === "number" ? value : undefined;
}

function optionalString(value: unknown): string | undefined {
  return typeof value === "string" ? value : undefined;
}

function optionalStrings(value: unknown): string[] | undefined {
  return Array.isArray(value) ? value.filter((item): item is string => typeof item === "string") : undefined;
}

/** Parses JSON bytes. */
export function parseJson(body: Uint8Array, requestId: string): unknown {
  try {
    return JSON.parse(new TextDecoder().decode(body));
  } catch (cause) {
    throw new TypeError(`Unexpected answer from Pressjet: not JSON (request ${requestId})`, { cause });
  }
}

/** Reads a rasterize answer, decoding each page's PNG data URL into bytes. */
export function readRaster(value: unknown, requestId: string): RasterResult {
  if (!isRecord(value) || !Array.isArray(value.pages)) {
    throw unexpected("no pages", requestId);
  }
  const pages: PageImage[] = value.pages.map((item: unknown) => {
    if (!isRecord(item)) {
      throw unexpected("a page is not an object", requestId);
    }
    return {
      pageNumber: numberField(item, "pageNumber", requestId),
      width: numberField(item, "width", requestId),
      height: numberField(item, "height", requestId),
      png: decodeBase64(stringField(item, "dataUrl", requestId)),
    };
  });
  return { totalPages: numberField(value, "totalPages", requestId), pages };
}

/** Reads a preview answer: the rasterize fields plus the PDF. */
export function readPreview(value: unknown, requestId: string): PreviewResult {
  const raster = readRaster(value, requestId);
  if (!isRecord(value)) {
    throw unexpected("not an object", requestId);
  }
  return { pdf: decodeBase64(stringField(value, "pdfBase64", requestId)), ...raster };
}

function readLimits(value: unknown): ServerLimits | undefined {
  if (!isRecord(value)) {
    return undefined;
  }
  const limits: ServerLimits = {};
  for (const key of [
    "maxPages",
    "maxNodes",
    "maxPixels",
    "maxRequestBytes",
    "maxResponseBytes",
    "timeoutMs",
  ] as const) {
    const number = optionalNumber(value[key]);
    if (number !== undefined) limits[key] = number;
  }
  return limits;
}

/** Reads the info answer, keeping the documented fields that have the documented types. */
export function readInfo(value: unknown, requestId: string): ServerInfo {
  if (!isRecord(value)) {
    throw unexpected("info is not an object", requestId);
  }
  const info: ServerInfo = {};
  const name = optionalString(value.name);
  const version = optionalString(value.version);
  const protocolVersion = optionalNumber(value.protocolVersion);
  const operations = optionalStrings(value.operations);
  const fonts = optionalStrings(value.fonts);
  const pageSizes = optionalStrings(value.pageSizes);
  const limits = readLimits(value.limits);
  if (name !== undefined) info.name = name;
  if (version !== undefined) info.version = version;
  if (protocolVersion !== undefined) info.protocolVersion = protocolVersion;
  if (operations !== undefined) info.operations = operations;
  if (fonts !== undefined) info.fonts = fonts;
  if (pageSizes !== undefined) info.pageSizes = pageSizes;
  if (limits !== undefined) info.limits = limits;
  return info;
}

/** Reads the health answer. */
export function readHealth(value: unknown, requestId: string): HealthResult {
  if (!isRecord(value)) {
    throw unexpected("health is not an object", requestId);
  }
  return {
    status: stringField(value, "status", requestId),
    version: optionalString(value.version) ?? "",
  };
}
