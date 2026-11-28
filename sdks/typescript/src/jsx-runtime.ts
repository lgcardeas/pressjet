/**
 * The JSX runtime. With `"jsx": "react-jsx"` and `"jsxImportSource": "pressjet"`, TypeScript and
 * bundlers call {@link jsx} for every element; no React is involved.
 *
 * @module
 */

import {
  type JsxChildren,
  normalizeChildren,
  type PressjetElement,
  type PressjetFragment,
} from "./components.js";

/** A component: a function from props to an element (or nothing). */
export type Component<Props> = (props: Props) => PressjetElement | null;

/** Groups children without a wrapper node (`<>…</>`). */
export function Fragment(props: { children?: JsxChildren }): PressjetFragment {
  return normalizeChildren(props.children);
}

/** Creates an element by calling its component with its props. The key is ignored. */
export function jsx<Props>(
  type: Component<Props>,
  props: Props,
  _key?: string | number,
): PressjetElement | null {
  return type(props);
}

/** Same as {@link jsx}; called for elements with several static children. */
export const jsxs = jsx;

/** Types TypeScript uses to check JSX written with `jsxImportSource: "pressjet"`. */
export declare namespace JSX {
  /** What every JSX expression produces. */
  type Element = PressjetElement;
  /** What may appear as a component. */
  type ElementType = Component<never>;
  /** No intrinsic elements: use the components (`<View>`, `<Text>`…). */
  interface IntrinsicElements {}
  /** Attributes every element accepts. */
  interface IntrinsicAttributes {
    /** Accepted for list rendering and ignored. */
    key?: string | number;
  }
  /** Children are passed in the `children` prop. */
  interface ElementChildrenAttribute {
    children: {};
  }
}
