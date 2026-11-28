/**
 * The development JSX runtime that tools load in development builds. It behaves like
 * `pressjet/jsx-runtime`.
 *
 * @module
 */

import { type Component, jsx } from "./jsx-runtime.js";
import type { PressjetElement } from "./components.js";

export { Fragment, type JSX } from "./jsx-runtime.js";

/** Creates an element; the development-only arguments are ignored. */
export function jsxDEV<Props>(
  type: Component<Props>,
  props: Props,
  key?: string | number,
  _isStatic?: boolean,
  _source?: unknown,
  _self?: unknown,
): PressjetElement | null {
  return jsx(type, props, key);
}
