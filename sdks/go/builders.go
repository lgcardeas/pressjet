package pressjet

import (
	"encoding/base64"
	"encoding/json"
	"errors"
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

// PageSize is a named paper size, optionally followed by landscape or portrait
// ("A4 landscape"), or a width and a height with units ("210mm 297mm").
type PageSize string

// Named page sizes.
const (
	A4     PageSize = "A4"
	A5     PageSize = "A5"
	Letter PageSize = "LETTER"
	Legal  PageSize = "LEGAL"
)

// Role is a node's place in the logical structure of a tagged (PDF/UA) document.
type Role string

// Roles.
const (
	RoleHeading    Role = "heading"
	RoleParagraph  Role = "paragraph"
	RoleList       Role = "list"
	RoleListItem   Role = "listItem"
	RoleLabel      Role = "label"
	RoleListBody   Role = "listBody"
	RoleTable      Role = "table"
	RoleTableHead  Role = "tableHead"
	RoleTableBody  Role = "tableBody"
	RoleRow        Role = "row"
	RoleHeaderCell Role = "headerCell"
	RoleCell       Role = "cell"
	RoleFigure     Role = "figure"
	RoleCaption    Role = "caption"
	RoleSection    Role = "section"
	RoleQuote      Role = "quote"
	// RoleArtifact leaves decoration out of the logical structure.
	RoleArtifact Role = "artifact"
)

// Standard is a PDF standard a document is written to and validated against.
type Standard string

// Standards.
const (
	// StandardPDFA2B is PDF/A-2b, for archiving; it needs a creation date.
	StandardPDFA2B Standard = "pdf-a-2b"
	// StandardPDFUA1 is PDF/UA-1, for accessibility; it needs a title and a language.
	StandardPDFUA1 Standard = "pdf-ua-1"
)

// Conformance lists the standards a PDF is written to and validated against. It is sent as an
// array and read from a single standard or an array.
type Conformance []Standard

// UnmarshalJSON reads one standard or an array of them.
func (c *Conformance) UnmarshalJSON(data []byte) error {
	if string(data) == "null" {
		return nil
	}
	var one Standard
	if err := json.Unmarshal(data, &one); err == nil {
		*c = Conformance{one}
		return nil
	}
	var list []Standard
	if err := json.Unmarshal(data, &list); err != nil {
		return errors.New("pressjet: conformance must be a standard or an array of standards")
	}
	*c = list
	return nil
}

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
	// Lang is the document's language, such as en or es-MX. PDF/UA-1 needs it.
	Lang string `json:"lang,omitempty"`
	// Created is when the document was made, ISO 8601 such as "2026-11-01T09:00:00Z".
	// PDF/A-2b needs it; the engine reads no clock.
	Created string `json:"created,omitempty"`
	// Conformance lists the standards the PDF is written to and validated against.
	Conformance Conformance `json:"conformance,omitempty"`
	// Size applies to a page.
	Size  PageSize `json:"size,omitempty"`
	Style *Style   `json:"style,omitempty"`
	// Fixed repeats the node on every page its parent spans (headers, footers).
	Fixed *bool `json:"fixed,omitempty"`
	// Wrap false keeps the node on one page, moving it whole to the next.
	Wrap *bool `json:"wrap,omitempty"`
	// Break starts the node on a new page.
	Break *bool `json:"break,omitempty"`
	// KeepTogether moves a view or text whole when it fits on a page. Taller ones can split.
	KeepTogether *bool `json:"keepTogether,omitempty"`
	// PageNumberText replaces a text node's children; {pageNumber} and {totalPages} are filled in.
	PageNumberText string `json:"pageNumberText,omitempty"`
	// Src is an image's PNG or JPEG bytes as base64, or a data: URL.
	Src string `json:"src,omitempty"`
	// KeepWithNext allows no page break between the node and the start of the next one (CSS
	// break-after: avoid).
	KeepWithNext *bool `json:"keepWithNext,omitempty"`
	// Role is the node's place in the logical structure of a tagged (PDF/UA) document.
	Role Role `json:"role,omitempty"`
	// Level is a heading's level, 1 to 6.
	Level int `json:"level,omitempty"`
	// Alt is the alternative text of an image or figure.
	Alt string `json:"alt,omitempty"`
	// ID is a unique name matching ^[A-Za-z0-9_.:-]{1,64}$: the layout report lists where the
	// node was placed ([CheckResult].Anchors), and the PDF carries it as a named destination.
	ID string `json:"id,omitempty"`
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
	// Lang is the document's language, such as en or es-MX. PDF/UA-1 needs it.
	Lang string
	// Created is when the document was made, ISO 8601; PDF/A-2b needs it. A [time.Time]
	// formatted with [time.RFC3339] fits.
	Created     string
	Conformance Conformance
}

// PageProps are the properties of [Page].
type PageProps struct {
	Size  PageSize
	Style *Style
}

// ViewProps are the properties of [View]. Use [Bool] for Fixed, Wrap, Break, KeepTogether and
// KeepWithNext. Role, Level, Alt and ID are described at [Properties].
type ViewProps struct {
	Style        *Style
	Fixed        *bool
	Wrap         *bool
	Break        *bool
	KeepTogether *bool
	KeepWithNext *bool
	Role         Role
	Level        int
	Alt          string
	ID           string
}

// TextProps are the properties of [Text]. Use [Bool] for Fixed, Wrap, Break, KeepTogether and
// KeepWithNext. Role, Level, Alt and ID are described at [Properties].
type TextProps struct {
	Style        *Style
	Fixed        *bool
	Wrap         *bool
	Break        *bool
	KeepTogether *bool
	KeepWithNext *bool
	Role         Role
	Level        int
	Alt          string
	ID           string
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
	// KeepWithNext, Role, Alt and ID are described at [Properties].
	KeepWithNext *bool
	Role         Role
	Alt          string
	ID           string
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
		Type: NodeDocument,
		Properties: Properties{
			Title: props.Title, Author: props.Author, Lang: props.Lang, Created: props.Created,
			Conformance: props.Conformance,
		},
		Children: children(pages),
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
			KeepTogether: props.KeepTogether, KeepWithNext: props.KeepWithNext,
			Role: props.Role, Level: props.Level, Alt: props.Alt, ID: props.ID,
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
			KeepTogether: props.KeepTogether, KeepWithNext: props.KeepWithNext,
			Role: props.Role, Level: props.Level, Alt: props.Alt, ID: props.ID,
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
			KeepWithNext: props.KeepWithNext, Role: props.Role, Alt: props.Alt, ID: props.ID,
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
