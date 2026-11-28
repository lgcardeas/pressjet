<?php

declare(strict_types=1);

/**
 * Builders for Pressjet document trees.
 *
 * ```php
 * use function Pressjet\{document, page, view, text, image, pageNumber};
 * ```
 *
 * Children may be strings, numbers (inside text), nodes, or arrays of them, which are flattened;
 * null and false are dropped so conditional content reads naturally. Properties left unset or
 * null are omitted. Unknown property or style keys throw {@see \InvalidArgumentException}.
 */

namespace Pressjet;

/**
 * The root of a document: one or more pages.
 *
 * @param array{title?: string|null, author?: string|null} $properties
 * @param Page|iterable<mixed>|null|false ...$pages
 */
function document(array $properties, mixed ...$pages): Document
{
    return new Document($properties, $pages);
}

/**
 * A page template; content that does not fit continues on new pages of the same size and
 * style.
 *
 * @param array{
 *     size?: 'LETTER'|'A4'|'LEGAL'|'A5'|null,
 *     style?: array{
 *         flex?: int|float|string,
 *         flexDirection?: 'column'|'row'|'column-reverse'|'row-reverse',
 *         flexWrap?: 'nowrap'|'wrap'|'wrap-reverse',
 *         alignSelf?: 'auto'|'flex-start'|'flex-end'|'center'|'stretch'|'baseline',
 *         alignItems?: 'flex-start'|'flex-end'|'center'|'stretch'|'baseline',
 *         justifyContent?: 'flex-start'|'flex-end'|'center'|'space-between'|'space-around'|'space-evenly',
 *         gap?: int|float|string,
 *         width?: int|float|string,
 *         height?: int|float|string,
 *         maxWidth?: int|float|string,
 *         maxHeight?: int|float|string,
 *         minWidth?: int|float|string,
 *         minHeight?: int|float|string,
 *         top?: int|float|string,
 *         bottom?: int|float|string,
 *         left?: int|float|string,
 *         right?: int|float|string,
 *         padding?: int|float|string,
 *         paddingVertical?: int|float|string,
 *         paddingHorizontal?: int|float|string,
 *         paddingTop?: int|float|string,
 *         paddingBottom?: int|float|string,
 *         paddingLeft?: int|float|string,
 *         paddingRight?: int|float|string,
 *         margin?: int|float|string,
 *         marginTop?: int|float|string,
 *         marginBottom?: int|float|string,
 *         marginLeft?: int|float|string,
 *         marginRight?: int|float|string,
 *         fontFamily?: 'Helvetica'|'Times-Roman'|'Courier'|'Archivo',
 *         fontSize?: int|float|string,
 *         fontWeight?: int|float|'thin'|'hairline'|'ultralight'|'extralight'|'light'|'normal'|'medium'|'semibold'|'demibold'|'bold'|'ultrabold'|'extrabold'|'heavy'|'black',
 *         letterSpacing?: int|float|string,
 *         lineHeight?: int|float|string,
 *         textAlign?: 'left'|'right'|'center'|'justify',
 *         color?: string,
 *         backgroundColor?: string,
 *         position?: 'relative'|'absolute',
 *         borderRadius?: int|float|string,
 *         borderWidth?: int|float|string,
 *         borderColor?: string,
 *         borderStyle?: 'solid'|'dashed'|'dotted',
 *         borderTopWidth?: int|float|string,
 *         borderBottomWidth?: int|float|string,
 *         borderTopColor?: string,
 *         borderBottomColor?: string,
 *         objectFit?: 'fill'|'contain'|'cover'|'none'|'scale-down',
 *         objectPosition?: string,
 *         opacity?: int|float,
 *     }|null,
 * } $properties
 * @param View|Text|Image|iterable<mixed>|null|false ...$children
 */
function page(array $properties, mixed ...$children): Page
{
    return new Page($properties, $children);
}

/**
 * A flexbox container, like a div.
 *
 * @param array{
 *     style?: array{
 *         flex?: int|float|string,
 *         flexDirection?: 'column'|'row'|'column-reverse'|'row-reverse',
 *         flexWrap?: 'nowrap'|'wrap'|'wrap-reverse',
 *         alignSelf?: 'auto'|'flex-start'|'flex-end'|'center'|'stretch'|'baseline',
 *         alignItems?: 'flex-start'|'flex-end'|'center'|'stretch'|'baseline',
 *         justifyContent?: 'flex-start'|'flex-end'|'center'|'space-between'|'space-around'|'space-evenly',
 *         gap?: int|float|string,
 *         width?: int|float|string,
 *         height?: int|float|string,
 *         maxWidth?: int|float|string,
 *         maxHeight?: int|float|string,
 *         minWidth?: int|float|string,
 *         minHeight?: int|float|string,
 *         top?: int|float|string,
 *         bottom?: int|float|string,
 *         left?: int|float|string,
 *         right?: int|float|string,
 *         padding?: int|float|string,
 *         paddingVertical?: int|float|string,
 *         paddingHorizontal?: int|float|string,
 *         paddingTop?: int|float|string,
 *         paddingBottom?: int|float|string,
 *         paddingLeft?: int|float|string,
 *         paddingRight?: int|float|string,
 *         margin?: int|float|string,
 *         marginTop?: int|float|string,
 *         marginBottom?: int|float|string,
 *         marginLeft?: int|float|string,
 *         marginRight?: int|float|string,
 *         fontFamily?: 'Helvetica'|'Times-Roman'|'Courier'|'Archivo',
 *         fontSize?: int|float|string,
 *         fontWeight?: int|float|'thin'|'hairline'|'ultralight'|'extralight'|'light'|'normal'|'medium'|'semibold'|'demibold'|'bold'|'ultrabold'|'extrabold'|'heavy'|'black',
 *         letterSpacing?: int|float|string,
 *         lineHeight?: int|float|string,
 *         textAlign?: 'left'|'right'|'center'|'justify',
 *         color?: string,
 *         backgroundColor?: string,
 *         position?: 'relative'|'absolute',
 *         borderRadius?: int|float|string,
 *         borderWidth?: int|float|string,
 *         borderColor?: string,
 *         borderStyle?: 'solid'|'dashed'|'dotted',
 *         borderTopWidth?: int|float|string,
 *         borderBottomWidth?: int|float|string,
 *         borderTopColor?: string,
 *         borderBottomColor?: string,
 *         objectFit?: 'fill'|'contain'|'cover'|'none'|'scale-down',
 *         objectPosition?: string,
 *         opacity?: int|float,
 *     }|null,
 *     fixed?: bool|null,
 *     wrap?: bool|null,
 *     keepTogether?: bool|null,
 *     break?: bool|null,
 * } $properties `fixed` repeats the node on every page its parent spans, `wrap: false` keeps
 *              it on one page, `break` starts it on a new page.
 * @param View|Text|Image|iterable<mixed>|null|false ...$children
 */
function view(array $properties, mixed ...$children): View
{
    return new View($properties, $children);
}

/**
 * A paragraph. Strings and numbers are its text; nested text nodes are spans with their
 * own style.
 *
 * @param array{
 *     style?: array{
 *         flex?: int|float|string,
 *         flexDirection?: 'column'|'row'|'column-reverse'|'row-reverse',
 *         flexWrap?: 'nowrap'|'wrap'|'wrap-reverse',
 *         alignSelf?: 'auto'|'flex-start'|'flex-end'|'center'|'stretch'|'baseline',
 *         alignItems?: 'flex-start'|'flex-end'|'center'|'stretch'|'baseline',
 *         justifyContent?: 'flex-start'|'flex-end'|'center'|'space-between'|'space-around'|'space-evenly',
 *         gap?: int|float|string,
 *         width?: int|float|string,
 *         height?: int|float|string,
 *         maxWidth?: int|float|string,
 *         maxHeight?: int|float|string,
 *         minWidth?: int|float|string,
 *         minHeight?: int|float|string,
 *         top?: int|float|string,
 *         bottom?: int|float|string,
 *         left?: int|float|string,
 *         right?: int|float|string,
 *         padding?: int|float|string,
 *         paddingVertical?: int|float|string,
 *         paddingHorizontal?: int|float|string,
 *         paddingTop?: int|float|string,
 *         paddingBottom?: int|float|string,
 *         paddingLeft?: int|float|string,
 *         paddingRight?: int|float|string,
 *         margin?: int|float|string,
 *         marginTop?: int|float|string,
 *         marginBottom?: int|float|string,
 *         marginLeft?: int|float|string,
 *         marginRight?: int|float|string,
 *         fontFamily?: 'Helvetica'|'Times-Roman'|'Courier'|'Archivo',
 *         fontSize?: int|float|string,
 *         fontWeight?: int|float|'thin'|'hairline'|'ultralight'|'extralight'|'light'|'normal'|'medium'|'semibold'|'demibold'|'bold'|'ultrabold'|'extrabold'|'heavy'|'black',
 *         letterSpacing?: int|float|string,
 *         lineHeight?: int|float|string,
 *         textAlign?: 'left'|'right'|'center'|'justify',
 *         color?: string,
 *         backgroundColor?: string,
 *         position?: 'relative'|'absolute',
 *         borderRadius?: int|float|string,
 *         borderWidth?: int|float|string,
 *         borderColor?: string,
 *         borderStyle?: 'solid'|'dashed'|'dotted',
 *         borderTopWidth?: int|float|string,
 *         borderBottomWidth?: int|float|string,
 *         borderTopColor?: string,
 *         borderBottomColor?: string,
 *         objectFit?: 'fill'|'contain'|'cover'|'none'|'scale-down',
 *         objectPosition?: string,
 *         opacity?: int|float,
 *     }|null,
 *     fixed?: bool|null,
 *     wrap?: bool|null,
 *     break?: bool|null,
 *     pageNumberText?: string|null,
 * } $properties
 * @param string|int|float|Text|Image|iterable<mixed>|null|false ...$children
 */
function text(array $properties, mixed ...$children): Text
{
    return new Text($properties, $children);
}

/**
 * A PNG or JPEG image. Give exactly one source: `bytes` holds the raw file contents, which
 * the SDK base64-encodes; `src` holds base64 or a `data:` URL, sent unchanged.
 *
 * @param array{
 *     flex?: int|float|string,
 *     flexDirection?: 'column'|'row'|'column-reverse'|'row-reverse',
 *     flexWrap?: 'nowrap'|'wrap'|'wrap-reverse',
 *     alignSelf?: 'auto'|'flex-start'|'flex-end'|'center'|'stretch'|'baseline',
 *     alignItems?: 'flex-start'|'flex-end'|'center'|'stretch'|'baseline',
 *     justifyContent?: 'flex-start'|'flex-end'|'center'|'space-between'|'space-around'|'space-evenly',
 *     gap?: int|float|string,
 *     width?: int|float|string,
 *     height?: int|float|string,
 *     maxWidth?: int|float|string,
 *     maxHeight?: int|float|string,
 *     minWidth?: int|float|string,
 *     minHeight?: int|float|string,
 *     top?: int|float|string,
 *     bottom?: int|float|string,
 *     left?: int|float|string,
 *     right?: int|float|string,
 *     padding?: int|float|string,
 *     paddingVertical?: int|float|string,
 *     paddingHorizontal?: int|float|string,
 *     paddingTop?: int|float|string,
 *     paddingBottom?: int|float|string,
 *     paddingLeft?: int|float|string,
 *     paddingRight?: int|float|string,
 *     margin?: int|float|string,
 *     marginTop?: int|float|string,
 *     marginBottom?: int|float|string,
 *     marginLeft?: int|float|string,
 *     marginRight?: int|float|string,
 *     fontFamily?: 'Helvetica'|'Times-Roman'|'Courier'|'Archivo',
 *     fontSize?: int|float|string,
 *     fontWeight?: int|float|'thin'|'hairline'|'ultralight'|'extralight'|'light'|'normal'|'medium'|'semibold'|'demibold'|'bold'|'ultrabold'|'extrabold'|'heavy'|'black',
 *     letterSpacing?: int|float|string,
 *     lineHeight?: int|float|string,
 *     textAlign?: 'left'|'right'|'center'|'justify',
 *     color?: string,
 *     backgroundColor?: string,
 *     position?: 'relative'|'absolute',
 *     borderRadius?: int|float|string,
 *     borderWidth?: int|float|string,
 *     borderColor?: string,
 *     borderStyle?: 'solid'|'dashed'|'dotted',
 *     borderTopWidth?: int|float|string,
 *     borderBottomWidth?: int|float|string,
 *     borderTopColor?: string,
 *     borderBottomColor?: string,
 *     objectFit?: 'fill'|'contain'|'cover'|'none'|'scale-down',
 *     objectPosition?: string,
 *     opacity?: int|float,
 * }|null $style
 */
function image(
    ?string $src = null,
    ?string $bytes = null,
    ?array $style = null,
    ?bool $fixed = null,
    ?bool $wrap = null,
    ?bool $break = null,
): Image {
    return new Image(src: $src, bytes: $bytes, style: $style, fixed: $fixed, wrap: $wrap, break: $break);
}

/**
 * A text node showing the page number; `{pageNumber}` and `{totalPages}` are filled in.
 * It is fixed (repeated on every page) unless `fixed` is false.
 *
 * @param array{
 *     flex?: int|float|string,
 *     flexDirection?: 'column'|'row'|'column-reverse'|'row-reverse',
 *     flexWrap?: 'nowrap'|'wrap'|'wrap-reverse',
 *     alignSelf?: 'auto'|'flex-start'|'flex-end'|'center'|'stretch'|'baseline',
 *     alignItems?: 'flex-start'|'flex-end'|'center'|'stretch'|'baseline',
 *     justifyContent?: 'flex-start'|'flex-end'|'center'|'space-between'|'space-around'|'space-evenly',
 *     gap?: int|float|string,
 *     width?: int|float|string,
 *     height?: int|float|string,
 *     maxWidth?: int|float|string,
 *     maxHeight?: int|float|string,
 *     minWidth?: int|float|string,
 *     minHeight?: int|float|string,
 *     top?: int|float|string,
 *     bottom?: int|float|string,
 *     left?: int|float|string,
 *     right?: int|float|string,
 *     padding?: int|float|string,
 *     paddingVertical?: int|float|string,
 *     paddingHorizontal?: int|float|string,
 *     paddingTop?: int|float|string,
 *     paddingBottom?: int|float|string,
 *     paddingLeft?: int|float|string,
 *     paddingRight?: int|float|string,
 *     margin?: int|float|string,
 *     marginTop?: int|float|string,
 *     marginBottom?: int|float|string,
 *     marginLeft?: int|float|string,
 *     marginRight?: int|float|string,
 *     fontFamily?: 'Helvetica'|'Times-Roman'|'Courier'|'Archivo',
 *     fontSize?: int|float|string,
 *     fontWeight?: int|float|'thin'|'hairline'|'ultralight'|'extralight'|'light'|'normal'|'medium'|'semibold'|'demibold'|'bold'|'ultrabold'|'extrabold'|'heavy'|'black',
 *     letterSpacing?: int|float|string,
 *     lineHeight?: int|float|string,
 *     textAlign?: 'left'|'right'|'center'|'justify',
 *     color?: string,
 *     backgroundColor?: string,
 *     position?: 'relative'|'absolute',
 *     borderRadius?: int|float|string,
 *     borderWidth?: int|float|string,
 *     borderColor?: string,
 *     borderStyle?: 'solid'|'dashed'|'dotted',
 *     borderTopWidth?: int|float|string,
 *     borderBottomWidth?: int|float|string,
 *     borderTopColor?: string,
 *     borderBottomColor?: string,
 *     objectFit?: 'fill'|'contain'|'cover'|'none'|'scale-down',
 *     objectPosition?: string,
 *     opacity?: int|float,
 * }|null $style
 */
function pageNumber(
    string $template = '{pageNumber} / {totalPages}',
    ?array $style = null,
    bool $fixed = true,
): Text {
    return new Text(['fixed' => $fixed, 'pageNumberText' => $template, 'style' => $style], []);
}
