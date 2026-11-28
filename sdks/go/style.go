package pressjet

import (
	"encoding/json"
	"errors"
	"strconv"
)

// Length is a style value that is either a bare number or a string such as "2cm", "50%",
// "auto" or a multi-value shorthand like "4 8". Make one with [Pt], [Num], [Pct], [Len] or use
// [Auto]. A nil *Length is unset and omitted from the JSON.
type Length struct {
	number   float64
	text     string
	isNumber bool
}

// Pt is a length in points, sent as a bare number.
func Pt(points float64) *Length { return &Length{number: points, isNumber: true} }

// Num is a bare number, for values that are not lengths such as flex or a lineHeight factor.
func Num(value float64) *Length { return &Length{number: value, isNumber: true} }

// Pct is a percentage of the parent, sent as "<percent>%".
func Pct(percent float64) *Length {
	return &Length{text: strconv.FormatFloat(percent, 'f', -1, 64) + "%"}
}

// Len is a length or shorthand written as a string, sent unchanged: "2cm", "1in", "4 8 4 8".
func Len(value string) *Length { return &Length{text: value} }

// Auto is the "auto" length.
var Auto = Len("auto")

// MarshalJSON writes the number or the string.
func (l Length) MarshalJSON() ([]byte, error) {
	if l.isNumber {
		return json.Marshal(l.number)
	}
	return json.Marshal(l.text)
}

// UnmarshalJSON reads a number or a string.
func (l *Length) UnmarshalJSON(data []byte) error {
	var number float64
	if err := json.Unmarshal(data, &number); err == nil {
		*l = Length{number: number, isNumber: true}
		return nil
	}
	var text string
	if err := json.Unmarshal(data, &text); err != nil {
		return errors.New("pressjet: a length must be a number or a string")
	}
	*l = Length{text: text}
	return nil
}

// String returns the length as it is sent.
func (l Length) String() string {
	if l.isNumber {
		return strconv.FormatFloat(l.number, 'f', -1, 64)
	}
	return l.text
}

// FontWeight is a named weight such as [FontWeightBold], or a number from 1 to 1000 made with
// [Weight]. Numeric weights are sent as JSON numbers.
type FontWeight string

// Named font weights.
const (
	FontWeightThin       FontWeight = "thin"
	FontWeightHairline   FontWeight = "hairline"
	FontWeightUltralight FontWeight = "ultralight"
	FontWeightExtralight FontWeight = "extralight"
	FontWeightLight      FontWeight = "light"
	FontWeightNormal     FontWeight = "normal"
	FontWeightMedium     FontWeight = "medium"
	FontWeightSemibold   FontWeight = "semibold"
	FontWeightDemibold   FontWeight = "demibold"
	FontWeightBold       FontWeight = "bold"
	FontWeightUltrabold  FontWeight = "ultrabold"
	FontWeightExtrabold  FontWeight = "extrabold"
	FontWeightHeavy      FontWeight = "heavy"
	FontWeightBlack      FontWeight = "black"
)

// Weight is a numeric font weight from 1 to 1000, such as 600.
func Weight(value int) FontWeight { return FontWeight(strconv.Itoa(value)) }

// MarshalJSON writes numeric weights as numbers and named weights as strings.
func (w FontWeight) MarshalJSON() ([]byte, error) {
	if number, err := strconv.ParseFloat(string(w), 64); err == nil {
		return json.Marshal(number)
	}
	return json.Marshal(string(w))
}

// UnmarshalJSON reads a number or a name.
func (w *FontWeight) UnmarshalJSON(data []byte) error {
	var length Length
	if err := length.UnmarshalJSON(data); err != nil {
		return errors.New("pressjet: a font weight must be a number or a string")
	}
	*w = FontWeight(length.String())
	return nil
}

// FlexDirection is the main axis of a container.
type FlexDirection string

// Flex directions.
const (
	FlexDirectionColumn        FlexDirection = "column"
	FlexDirectionRow           FlexDirection = "row"
	FlexDirectionColumnReverse FlexDirection = "column-reverse"
	FlexDirectionRowReverse    FlexDirection = "row-reverse"
)

// FlexWrap decides whether children wrap onto more lines.
type FlexWrap string

// Flex wrap values.
const (
	FlexWrapNoWrap      FlexWrap = "nowrap"
	FlexWrapWrap        FlexWrap = "wrap"
	FlexWrapWrapReverse FlexWrap = "wrap-reverse"
)

// Align is used by alignItems and alignSelf. [AlignAuto] is valid only for alignSelf.
type Align string

// Alignment values.
const (
	AlignAuto      Align = "auto"
	AlignFlexStart Align = "flex-start"
	AlignFlexEnd   Align = "flex-end"
	AlignCenter    Align = "center"
	AlignStretch   Align = "stretch"
	AlignBaseline  Align = "baseline"
)

// JustifyContent distributes children along the main axis.
type JustifyContent string

// Justify content values.
const (
	JustifyFlexStart    JustifyContent = "flex-start"
	JustifyFlexEnd      JustifyContent = "flex-end"
	JustifyCenter       JustifyContent = "center"
	JustifySpaceBetween JustifyContent = "space-between"
	JustifySpaceAround  JustifyContent = "space-around"
	JustifySpaceEvenly  JustifyContent = "space-evenly"
)

// FontFamily is one of the fonts every Pressjet server embeds.
type FontFamily string

// Font families.
const (
	FontHelvetica  FontFamily = "Helvetica"
	FontTimesRoman FontFamily = "Times-Roman"
	FontCourier    FontFamily = "Courier"
	FontArchivo    FontFamily = "Archivo"
)

// TextAlign aligns lines of text.
type TextAlign string

// Text alignments.
const (
	TextAlignLeft    TextAlign = "left"
	TextAlignRight   TextAlign = "right"
	TextAlignCenter  TextAlign = "center"
	TextAlignJustify TextAlign = "justify"
)

// Position decides whether a node takes part in the flex layout.
type Position string

// Positions.
const (
	PositionRelative Position = "relative"
	PositionAbsolute Position = "absolute"
)

// BorderStyle is the line style of a border.
type BorderStyle string

// Border styles.
const (
	BorderSolid  BorderStyle = "solid"
	BorderDashed BorderStyle = "dashed"
	BorderDotted BorderStyle = "dotted"
)

// ObjectFit decides how an image fills its box.
type ObjectFit string

// Object fit values.
const (
	ObjectFitFill      ObjectFit = "fill"
	ObjectFitContain   ObjectFit = "contain"
	ObjectFitCover     ObjectFit = "cover"
	ObjectFitNone      ObjectFit = "none"
	ObjectFitScaleDown ObjectFit = "scale-down"
)

// Style lists every style property of spec/document.schema.json. Unset fields are omitted.
// Colors are CSS colors: a name, #rgb, #rrggbb, #rrggbbaa, rgb(), rgba() or hsl().
type Style struct {
	// Flex is a number n (grow n, shrink 1, basis 0) or "auto", "none", "initial" or
	// "<grow> <shrink> <basis>".
	Flex           *Length        `json:"flex,omitempty"`
	FlexDirection  FlexDirection  `json:"flexDirection,omitempty"`
	FlexWrap       FlexWrap       `json:"flexWrap,omitempty"`
	AlignSelf      Align          `json:"alignSelf,omitempty"`
	AlignItems     Align          `json:"alignItems,omitempty"`
	JustifyContent JustifyContent `json:"justifyContent,omitempty"`
	// Gap is the row gap, optionally followed by the column gap.
	Gap *Length `json:"gap,omitempty"`

	Width     *Length `json:"width,omitempty"`
	Height    *Length `json:"height,omitempty"`
	MaxWidth  *Length `json:"maxWidth,omitempty"`
	MaxHeight *Length `json:"maxHeight,omitempty"`
	MinWidth  *Length `json:"minWidth,omitempty"`
	MinHeight *Length `json:"minHeight,omitempty"`

	Top    *Length `json:"top,omitempty"`
	Bottom *Length `json:"bottom,omitempty"`
	Left   *Length `json:"left,omitempty"`
	Right  *Length `json:"right,omitempty"`

	// Padding is one to four lengths in CSS order: top, right, bottom, left.
	Padding           *Length `json:"padding,omitempty"`
	PaddingVertical   *Length `json:"paddingVertical,omitempty"`
	PaddingHorizontal *Length `json:"paddingHorizontal,omitempty"`
	PaddingTop        *Length `json:"paddingTop,omitempty"`
	PaddingBottom     *Length `json:"paddingBottom,omitempty"`
	PaddingLeft       *Length `json:"paddingLeft,omitempty"`
	PaddingRight      *Length `json:"paddingRight,omitempty"`

	// Margin is one to four lengths in CSS order; lengths may be auto.
	Margin       *Length `json:"margin,omitempty"`
	MarginTop    *Length `json:"marginTop,omitempty"`
	MarginBottom *Length `json:"marginBottom,omitempty"`
	MarginLeft   *Length `json:"marginLeft,omitempty"`
	MarginRight  *Length `json:"marginRight,omitempty"`

	FontFamily    FontFamily `json:"fontFamily,omitempty"`
	FontSize      *Length    `json:"fontSize,omitempty"`
	FontWeight    FontWeight `json:"fontWeight,omitempty"`
	LetterSpacing *Length    `json:"letterSpacing,omitempty"`
	// LineHeight as a bare number ([Num]) multiplies the font size; a length is absolute.
	LineHeight      *Length   `json:"lineHeight,omitempty"`
	TextAlign       TextAlign `json:"textAlign,omitempty"`
	Color           string    `json:"color,omitempty"`
	BackgroundColor string    `json:"backgroundColor,omitempty"`

	Position Position `json:"position,omitempty"`

	BorderRadius *Length `json:"borderRadius,omitempty"`
	// BorderWidth is a width or the shorthand "<width> <style> <color>".
	BorderWidth       *Length     `json:"borderWidth,omitempty"`
	BorderColor       string      `json:"borderColor,omitempty"`
	BorderStyle       BorderStyle `json:"borderStyle,omitempty"`
	BorderTopWidth    *Length     `json:"borderTopWidth,omitempty"`
	BorderBottomWidth *Length     `json:"borderBottomWidth,omitempty"`
	BorderTopColor    string      `json:"borderTopColor,omitempty"`
	BorderBottomColor string      `json:"borderBottomColor,omitempty"`

	ObjectFit ObjectFit `json:"objectFit,omitempty"`
	// ObjectPosition is keywords (left, center, right, top, bottom) or lengths, horizontal then
	// vertical.
	ObjectPosition string `json:"objectPosition,omitempty"`
	// Opacity from 0 to 1; use [Float] to set it.
	Opacity *float64 `json:"opacity,omitempty"`
}

// Bool returns a pointer to v, for the optional Fixed, Wrap and Break properties.
//
//go:fix inline
func Bool(v bool) *bool { return new(v) }

// Float returns a pointer to v, for optional numbers such as Style.Opacity.
//
//go:fix inline
func Float(v float64) *float64 { return new(v) }
