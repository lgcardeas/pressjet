package pressjet

import (
	"encoding/base64"
	"encoding/json"
	"fmt"
	"reflect"
	"strconv"
)

// NodeType names the kind of a [Node].
type NodeType string

// Node types.
const (
	NodeDocument NodeType = "document"
	NodePage     NodeType = "page"
	NodeView     NodeType = "view"
	NodeText     NodeType = "text"
	NodeImage    NodeType = "image"
)

// PageSize is a named paper size.
type PageSize string

// Page sizes.
const (
	A4     PageSize = "A4"
	A5     PageSize = "A5"
	Letter PageSize = "LETTER"
	Legal  PageSize = "LEGAL"
)

// DefaultPageNumberTemplate is the template [PageNumber] uses when given an empty one.
const DefaultPageNumberTemplate = "{pageNumber} / {totalPages}"

// Node is one node of a document tree. It is a plain value that serializes to
// {"type", "properties", "children"} as spec/document.schema.json expects. Children holds
// strings (inside text) and *Node values. The builders are the usual way to make one.
type Node struct {
	Type       NodeType   `json:"type"`
	Properties Properties `json:"properties"`
	Children   []any      `json:"children"`
}

// Properties holds every node property. Each node type uses only some of them; unset ones are
// omitted from the JSON.
type Properties struct {
	// Title and Author apply to the document.
	Title  string `json:"title,omitempty"`
	Author string `json:"author,omitempty"`
	// Size applies to a page.
	Size  PageSize `json:"size,omitempty"`
	Style *Style   `json:"style,omitempty"`
	// Fixed repeats the node on every page its parent spans (headers, footers).
	Fixed *bool `json:"fixed,omitempty"`
	// Wrap false keeps the node on one page, moving it whole to the next.
	Wrap *bool `json:"wrap,omitempty"`
	// Break starts the node on a new page.
	Break *bool `json:"break,omitempty"`
	// KeepTogether moves a view whole when it fits on a page. Taller views can split.
	KeepTogether *bool `json:"keepTogether,omitempty"`
	// PageNumberText replaces a text node's children; {pageNumber} and {totalPages} are filled in.
	PageNumberText string `json:"pageNumberText,omitempty"`
	// Src is an image's PNG or JPEG bytes as base64, or a data: URL.
	Src string `json:"src,omitempty"`
}

// MarshalJSON always writes children as an array, never null.
func (n Node) MarshalJSON() ([]byte, error) {
	type plain Node
	if n.Children == nil {
		n.Children = []any{}
	}
	return json.Marshal(plain(n))
}

// DocumentProps are the properties of [Document].
type DocumentProps struct {
	Title  string
	Author string
}

// PageProps are the properties of [Page].
type PageProps struct {
	Size  PageSize
	Style *Style
}

// ViewProps are the properties of [View]. Use [Bool] for Fixed, Wrap and Break.
type ViewProps struct {
	Style        *Style
	Fixed        *bool
	Wrap         *bool
	Break        *bool
	KeepTogether *bool
}

// TextProps are the properties of [Text]. Use [Bool] for Fixed, Wrap and Break.
type TextProps struct {
	Style *Style
	Fixed *bool
	Wrap  *bool
	Break *bool
}

// ImageProps are the properties of [Image].
type ImageProps struct {
	// Src is the image: []byte holding PNG or JPEG data (base64-encoded for you), or a string
	// that is already base64 or a data: URL (sent unchanged).
	Src   any
	Style *Style
	Fixed *bool
	Wrap  *bool
	Break *bool
}

// PageNumberProps are the properties of [PageNumber]. Fixed defaults to true.
type PageNumberProps struct {
	Style *Style
	Fixed *bool
}

// Document makes the root node. Children are pages; nil values are dropped and slices are
// flattened.
func Document(props DocumentProps, pages ...any) *Node {
	return &Node{
		Type:       NodeDocument,
		Properties: Properties{Title: props.Title, Author: props.Author},
		Children:   children(pages),
	}
}

// Page makes a page template. Content that does not fit continues on new pages of the same
// size and style.
func Page(props PageProps, nodes ...any) *Node {
	return &Node{
		Type:       NodePage,
		Properties: Properties{Size: props.Size, Style: props.Style},
		Children:   children(nodes),
	}
}

// View makes a flexbox container, like a div.
func View(props ViewProps, nodes ...any) *Node {
	return &Node{
		Type: NodeView,
		Properties: Properties{
			Style: props.Style, Fixed: props.Fixed, Wrap: props.Wrap, Break: props.Break,
			KeepTogether: props.KeepTogether,
		},
		Children: children(nodes),
	}
}

// Text makes a paragraph. Children are strings, numbers (written as strings), and text or
// image nodes; nil and false are dropped and slices are flattened.
func Text(props TextProps, content ...any) *Node {
	return &Node{
		Type: NodeText,
		Properties: Properties{
			Style: props.Style, Fixed: props.Fixed, Wrap: props.Wrap, Break: props.Break,
		},
		Children: children(content),
	}
}

// Image makes a raster image node. It panics when props.Src is neither []byte nor string.
func Image(props ImageProps) *Node {
	return &Node{
		Type: NodeImage,
		Properties: Properties{
			Src:   encodeSource(props.Src),
			Style: props.Style, Fixed: props.Fixed, Wrap: props.Wrap, Break: props.Break,
		},
		Children: []any{},
	}
}

// PageNumber makes a text node showing the page number. An empty template means
// [DefaultPageNumberTemplate]; the node is fixed unless props.Fixed says otherwise.
func PageNumber(template string, props PageNumberProps) *Node {
	if template == "" {
		template = DefaultPageNumberTemplate
	}
	fixed := props.Fixed
	if fixed == nil {
		fixed = new(true)
	}
	return &Node{
		Type:       NodeText,
		Properties: Properties{Style: props.Style, Fixed: fixed, PageNumberText: template},
		Children:   []any{},
	}
}

func encodeSource(src any) string {
	switch value := src.(type) {
	case []byte:
		return base64.StdEncoding.EncodeToString(value)
	case string:
		return value
	default:
		panic(fmt.Sprintf("pressjet: an image src must be []byte or string, not %T", src))
	}
}

func children(values []any) []any {
	out := make([]any, 0, len(values))
	for _, value := range values {
		out = appendChild(out, value)
	}
	return out
}

func appendChild(out []any, value any) []any {
	switch child := value.(type) {
	case nil:
		return out
	case *Node:
		if child == nil {
			return out
		}
		return append(out, child)
	case Node:
		return append(out, &child)
	case string:
		return append(out, child)
	case bool:
		if !child {
			return out
		}
		panic("pressjet: true is not a valid child; use a string")
	case int, int8, int16, int32, int64, uint, uint8, uint16, uint32, uint64:
		return append(out, fmt.Sprint(child))
	case float32:
		return append(out, strconv.FormatFloat(float64(child), 'f', -1, 32))
	case float64:
		return append(out, strconv.FormatFloat(child, 'f', -1, 64))
	case fmt.Stringer:
		return append(out, child.String())
	}
	list := reflect.ValueOf(value)
	if list.Kind() == reflect.Slice || list.Kind() == reflect.Array {
		for i := 0; i < list.Len(); i++ {
			out = appendChild(out, list.Index(i).Interface())
		}
		return out
	}
	panic(fmt.Sprintf("pressjet: %T is not a valid child; use strings, numbers or nodes", value))
}
