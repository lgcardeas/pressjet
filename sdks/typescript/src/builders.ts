/**
 * Builders for the document tree. Each returns a plain `{ type, properties, children }` value that
 * serializes to `spec/document.schema.json` as is.
 *
 * @module
 */

import { toBase64Input } from "./base64.js";
import type {
  BinaryInput,
  BlockNode,
  BoxProperties,
  DocumentNode,
  DocumentProperties,
  ImageNode,
  InlineNode,
  PageNode,
  PageProperties,
  Style,
  TextNode,
  TextProperties,
  ViewNode,
  ViewProperties,
} from "./types.js";

/** Values dropped from children, so conditional content reads naturally. */
export type Nothing = null | undefined | boolean;

/** A child, nothing, or a (nested) list of them; lists are flattened. */
export type Children<T> = T | Nothing | readonly Children<T>[];

/** A child of {@link text}: strings, numbers (turned into strings), spans and inline images. */
export type TextChild = string | number | TextNode | ImageNode;

/** Builder options: the node properties, where an `undefined` value means "leave unset". */
export type Options<Properties> = { [Key in keyof Properties]?: Properties[Key] | undefined };

/** Options of {@link document}. */
export interface DocumentOptions extends Options<Omit<DocumentProperties, "created">> {
  /** When the document was made. A `Date` is sent as RFC 3339 in UTC; a string is sent unchanged. */
  created?: Date | string | undefined;
}

/** Options of {@link page}. */
export type PageOptions = Options<PageProperties>;

/** Options shared by {@link view}, {@link text} and {@link image}. */
export type BoxOptions = Options<BoxProperties>;

/** Options of {@link view}. */
export type ViewOptions = Options<ViewProperties>;

/** Options of {@link text}. The page-number template is set with {@link pageNumber}. */
export type TextOptions = Options<Omit<TextProperties, "pageNumberText">>;

/** Options of {@link image}. */
export interface ImageOptions extends BoxOptions {
  /** Bytes, base64 or a `data:` URL. Bytes are sent as standard padded base64. */
  src: BinaryInput;
}

/** Options of {@link pageNumber}. */
export interface PageNumberOptions {
  /** The text style. */
  style?: Style | undefined;
  /** Repeat on every page. Defaults to `true`. */
  fixed?: boolean | undefined;
}

/** The template {@link pageNumber} uses by default. */
export const DEFAULT_PAGE_NUMBER_TEMPLATE = "{pageNumber} / {totalPages}";

/** Flattens nested lists and drops nothing values. */
export function flattenChildren<T>(children: readonly Children<T>[]): T[] {
  const flat: T[] = [];
  const visit = (child: Children<T>): void => {
    if (child === null || child === undefined || typeof child === "boolean") {
      return;
    }
    if (isChildList(child)) {
      for (const nested of child) {
        visit(nested);
      }
      return;
    }
    flat.push(child);
  };
  for (const child of children) {
    visit(child);
  }
  return flat;
}

function isChildList<T>(value: Children<T>): value is readonly Children<T>[] {
  return Array.isArray(value);
}

function boxProperties(options: BoxOptions): BoxProperties {
  const properties: BoxProperties = {};
  if (options.fixed !== undefined) properties.fixed = options.fixed;
  if (options.wrap !== undefined) properties.wrap = options.wrap;
  if (options.break !== undefined) properties.break = options.break;
  if (options.style !== undefined) properties.style = options.style;
  if (options.keepWithNext !== undefined) properties.keepWithNext = options.keepWithNext;
  if (options.role !== undefined) properties.role = options.role;
  if (options.alt !== undefined) properties.alt = options.alt;
  if (options.id !== undefined) properties.id = options.id;
  return properties;
}

/** Builds the document root. */
export function document(
  options: DocumentOptions = {},
  ...pages: readonly Children<PageNode>[]
): DocumentNode {
  const properties: DocumentProperties = {};
  if (options.title !== undefined) properties.title = options.title;
  if (options.author !== undefined) properties.author = options.author;
  if (options.lang !== undefined) properties.lang = options.lang;
  if (options.created !== undefined) {
    properties.created = options.created instanceof Date ? options.created.toISOString() : options.created;
  }
  if (options.conformance !== undefined) properties.conformance = options.conformance;
  return { type: "document", properties, children: flattenChildren(pages) };
}

/** Builds a page template; content that does not fit continues on new pages. */
export function page(options: PageOptions = {}, ...children: readonly Children<BlockNode>[]): PageNode {
  const properties: PageProperties = {};
  if (options.size !== undefined) properties.size = options.size;
  if (options.style !== undefined) properties.style = options.style;
  return { type: "page", properties, children: flattenChildren(children) };
}

/** Builds a flexbox container. */
export function view(options: ViewOptions = {}, ...children: readonly Children<BlockNode>[]): ViewNode {
  const properties: ViewProperties = boxProperties(options);
  if (options.keepTogether !== undefined) properties.keepTogether = options.keepTogether;
  if (options.level !== undefined) properties.level = options.level;
  return { type: "view", properties, children: flattenChildren(children) };
}

/** Builds a paragraph, or a span when nested in another text. Numbers become strings. */
export function text(options: TextOptions = {}, ...children: readonly Children<TextChild>[]): TextNode {
  const inline: InlineNode[] = flattenChildren(children).map((child) =>
    typeof child === "number" ? String(child) : child,
  );
  const properties: TextProperties = boxProperties(options);
  if (options.keepTogether !== undefined) properties.keepTogether = options.keepTogether;
  if (options.level !== undefined) properties.level = options.level;
  return { type: "text", properties, children: inline };
}

/** Builds a raster image (PNG or JPEG). Never split across pages. */
export function image(options: ImageOptions): ImageNode {
  return {
    type: "image",
    properties: { src: toBase64Input(options.src), ...boxProperties(options) },
    children: [],
  };
}

/**
 * Builds a text node that shows the page number; `{pageNumber}` and `{totalPages}` are filled in.
 * It repeats on every page unless `fixed` is `false`.
 */
export function pageNumber(
  template: string = DEFAULT_PAGE_NUMBER_TEMPLATE,
  options: PageNumberOptions = {},
): TextNode {
  const properties: TextProperties = { fixed: options.fixed ?? true, pageNumberText: template };
  if (options.style !== undefined) properties.style = options.style;
  return { type: "text", properties, children: [] };
}
