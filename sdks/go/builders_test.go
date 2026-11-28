package pressjet_test

import (
	"encoding/json"
	"testing"
	"time"

	pressjet "github.com/tonysantana1492/pressjet/sdks/go"
)

func TestTextChildrenAreNormalized(t *testing.T) {
	var missing *pressjet.Node
	showTotal := false
	node := pressjet.Text(pressjet.TextProps{},
		"Total: ", 42, " / ", 1.5, nil, missing, showTotal && true,
		[]any{" a", []string{" b", " c"}},
		pressjet.Text(pressjet.TextProps{}, "span"),
	)
	want := `{"type":"text","properties":{},"children":["Total: ","42"," / ","1.5"," a"," b"," c",` +
		`{"type":"text","properties":{},"children":["span"]}]}`
	assertJSONString(t, node, want)
}

func TestUnsetPropertiesAreOmittedAndFalseIsSent(t *testing.T) {
	assertJSONString(t, pressjet.View(pressjet.ViewProps{}),
		`{"type":"view","properties":{},"children":[]}`)
	assertJSONString(t, pressjet.View(pressjet.ViewProps{
		Wrap: pressjet.Bool(false), Fixed: pressjet.Bool(false), Break: pressjet.Bool(false),
	}), `{"type":"view","properties":{"wrap":false,"fixed":false,"break":false},"children":[]}`)
	assertJSONString(t, pressjet.Page(pressjet.PageProps{}),
		`{"type":"page","properties":{},"children":[]}`)
}

func TestStyleValues(t *testing.T) {
	style := &pressjet.Style{
		Width: pressjet.Pct(50), Height: pressjet.Len("2cm"), Margin: pressjet.Auto,
		Padding: pressjet.Len("4 8"), FontWeight: pressjet.Weight(600),
		LineHeight: pressjet.Num(1.4), Opacity: pressjet.Float(0),
	}
	assertJSONString(t, style, `{"width":"50%","height":"2cm","margin":"auto","padding":"4 8",`+
		`"fontWeight":600,"lineHeight":1.4,"opacity":0}`)
}

func TestImageSourceAndPageNumberDefaults(t *testing.T) {
	assertJSONString(t, pressjet.Image(pressjet.ImageProps{Src: []byte{1, 2, 3}}),
		`{"type":"image","properties":{"src":"AQID"},"children":[]}`)
	assertJSONString(t, pressjet.Image(pressjet.ImageProps{Src: "data:image/png;base64,AQID"}),
		`{"type":"image","properties":{"src":"data:image/png;base64,AQID"},"children":[]}`)
	assertJSONString(t, pressjet.PageNumber("", pressjet.PageNumberProps{}),
		`{"type":"text","properties":{"fixed":true,"pageNumberText":"{pageNumber} / {totalPages}"},"children":[]}`)
	assertJSONString(t, pressjet.PageNumber("{pageNumber}",
		pressjet.PageNumberProps{Fixed: pressjet.Bool(false)}),
		`{"type":"text","properties":{"fixed":false,"pageNumberText":"{pageNumber}"},"children":[]}`)
}

func TestImageRejectsOtherSources(t *testing.T) {
	defer func() {
		if recover() == nil {
			t.Fatal("expected a panic for an int src")
		}
	}()
	pressjet.Image(pressjet.ImageProps{Src: 7})
}

func TestFlowCommandsAndCreationDate(t *testing.T) {
	flow := pressjet.Flow{
		Page:         pressjet.FlowPage{Width: 100, Height: 100, Margin: 10},
		Defaults:     pressjet.FlowDefaults{Size: 10, Gap: 2, KeepTogether: pressjet.Bool(false)},
		CreationDate: time.Date(2026, 1, 2, 3, 4, 5, 0, time.FixedZone("x", 3600)),
		Commands: []pressjet.FlowCommand{
			{Type: pressjet.FlowReserve, Amount: 0},
			pressjet.FlowImageBytes([]byte{1, 2, 3}),
		},
	}
	assertJSONString(t, flow, `{"page":{"width":100,"height":100,"margin":10},`+
		`"defaults":{"size":10,"gap":2,"keepTogether":false},`+
		`"commands":[{"type":"reserve","amount":0},{"type":"image","src":"AQID"}],`+
		`"creationDate":"2026-01-02T02:04:05Z"}`)
}

func assertJSONString(t *testing.T, value any, want string) {
	t.Helper()
	got, err := json.Marshal(value)
	if err != nil {
		t.Fatal(err)
	}
	var gotTree, wantTree any
	if err := json.Unmarshal(got, &gotTree); err != nil {
		t.Fatal(err)
	}
	if err := json.Unmarshal([]byte(want), &wantTree); err != nil {
		t.Fatalf("bad expectation %s: %v", want, err)
	}
	if !jsonEqual(gotTree, wantTree) {
		t.Fatalf("got  %s\nwant %s", got, want)
	}
}

func jsonEqual(a, b any) bool {
	left, _ := json.Marshal(a)
	right, _ := json.Marshal(b)
	return string(left) == string(right)
}
