package pressjet

import (
	"encoding/json"
	"time"
)

// Flow is a list of commands drawn top to bottom on fixed pages, for long plain text such as
// terms or logs, without a layout tree (spec/flow.schema.json). Send it with [Client.Draw].
type Flow struct {
	Page     FlowPage      `json:"page"`
	Defaults FlowDefaults  `json:"defaults"`
	Commands []FlowCommand `json:"commands"`
	Title    string        `json:"title,omitempty"`
	// CreationDate is sent as RFC 3339 in UTC when set.
	CreationDate time.Time `json:"-"`
	// Footer is drawn on every page; {pageNumber} and {totalPages} are filled in.
	Footer *FlowFooter `json:"footer,omitempty"`
}

// MarshalJSON writes the flow, with commands as an array and the creation date in UTC.
func (f Flow) MarshalJSON() ([]byte, error) {
	type plain Flow
	out := struct {
		plain
		CreationDate string `json:"creationDate,omitempty"`
	}{plain: plain(f)}
	if out.Commands == nil {
		out.Commands = []FlowCommand{}
	}
	if !f.CreationDate.IsZero() {
		out.CreationDate = f.CreationDate.UTC().Format(time.RFC3339Nano)
	}
	return json.Marshal(out)
}

// FlowPage is the page size and margin, in points.
type FlowPage struct {
	Width  float64 `json:"width"`
	Height float64 `json:"height"`
	// Margin applies to every side.
	Margin float64 `json:"margin"`
}

// FlowDefaults apply to every text command that does not set its own values.
type FlowDefaults struct {
	// Size is the font size in points.
	Size float64 `json:"size"`
	// Gap is the space after each text command.
	Gap   float64 `json:"gap"`
	Color *RGB    `json:"color,omitempty"`
	// KeepTogether moves a text command whole to the next page instead of splitting it.
	KeepTogether *bool `json:"keepTogether,omitempty"`
}

// RGB is a color as red, green and blue from 0 to 1.
type RGB [3]float64

// FlowFooter is text drawn at a fixed position on every page.
type FlowFooter struct {
	Text  string  `json:"text"`
	X     float64 `json:"x"`
	Y     float64 `json:"y"`
	Size  float64 `json:"size"`
	Color RGB     `json:"color"`
}

// FlowCommandType names a flow command.
type FlowCommandType string

// Flow command types.
const (
	// FlowText draws Text, with optional Font, Size and Gap.
	FlowText FlowCommandType = "text"
	// FlowSpace moves down by Amount.
	FlowSpace FlowCommandType = "space"
	// FlowReserve starts a new page unless Amount points are left.
	FlowReserve FlowCommandType = "reserve"
	// FlowPageBreak starts a new page.
	FlowPageBreak FlowCommandType = "page"
	// FlowImage draws Src, with optional MaximumHeight, GapBefore and GapAfter.
	FlowImage FlowCommandType = "image"
)

// FlowFont is the font of a text command.
type FlowFont string

// Flow fonts.
const (
	FlowFontRegular FlowFont = "regular"
	FlowFontBold    FlowFont = "bold"
)

// FlowCommand is one command. Only the fields its Type uses are sent; zero optional values are
// omitted.
type FlowCommand struct {
	Type FlowCommandType

	Text string
	Font FlowFont
	Size float64
	Gap  float64

	// Amount, in points, for FlowSpace and FlowReserve (always sent for them, even 0).
	Amount float64

	// Src is base64 or a data: URL; [FlowImageBytes] encodes raw bytes.
	Src           string
	MaximumHeight float64
	GapBefore     float64
	GapAfter      float64
}

// FlowImageBytes makes an image command from PNG or JPEG bytes.
func FlowImageBytes(image []byte) FlowCommand {
	return FlowCommand{Type: FlowImage, Src: encodeSource(image)}
}

// MarshalJSON writes the fields that belong to the command's type.
func (c FlowCommand) MarshalJSON() ([]byte, error) {
	switch c.Type {
	case FlowText:
		return json.Marshal(struct {
			Type FlowCommandType `json:"type"`
			Text string          `json:"text"`
			Font FlowFont        `json:"font,omitempty"`
			Size float64         `json:"size,omitempty"`
			Gap  float64         `json:"gap,omitempty"`
		}{c.Type, c.Text, c.Font, c.Size, c.Gap})
	case FlowSpace, FlowReserve:
		return json.Marshal(struct {
			Type   FlowCommandType `json:"type"`
			Amount float64         `json:"amount"`
		}{c.Type, c.Amount})
	case FlowImage:
		return json.Marshal(struct {
			Type          FlowCommandType `json:"type"`
			Src           string          `json:"src"`
			MaximumHeight float64         `json:"maximumHeight,omitempty"`
			GapBefore     float64         `json:"gapBefore,omitempty"`
			GapAfter      float64         `json:"gapAfter,omitempty"`
		}{c.Type, c.Src, c.MaximumHeight, c.GapBefore, c.GapAfter})
	default:
		return json.Marshal(struct {
			Type FlowCommandType `json:"type"`
		}{c.Type})
	}
}
