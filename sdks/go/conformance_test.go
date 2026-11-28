package pressjet_test

import (
	"bytes"
	"encoding/base64"
	"encoding/json"
	"os"
	"path/filepath"
	"reflect"
	"testing"

	pressjet "github.com/tonysantana1492/pressjet/sdks/go"
)

const fixturePNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg=="

// invoiceDocument builds spec/fixtures/invoice.document.json with the builders.
func invoiceDocument(t testing.TB) *pressjet.Node {
	t.Helper()
	png, err := base64.StdEncoding.DecodeString(fixturePNG)
	if err != nil {
		t.Fatal(err)
	}
	return pressjet.Document(pressjet.DocumentProps{Title: "Invoice INV-001", Author: "Pressjet"},
		pressjet.Page(pressjet.PageProps{Size: pressjet.A4, Style: &pressjet.Style{
			Padding: pressjet.Pt(40), FontFamily: pressjet.FontHelvetica,
			FontSize: pressjet.Pt(10), Color: "#111827",
		}},
			pressjet.View(pressjet.ViewProps{Fixed: new(true), Style: &pressjet.Style{
				FlexDirection:  pressjet.FlexDirectionRow,
				JustifyContent: pressjet.JustifySpaceBetween,
				MarginBottom:   pressjet.Pt(24),
			}},
				pressjet.Image(pressjet.ImageProps{Src: png, Style: &pressjet.Style{
					Width: pressjet.Pt(48), Height: pressjet.Pt(48),
				}}),
				pressjet.Text(pressjet.TextProps{Style: &pressjet.Style{
					FontSize: pressjet.Pt(20), FontWeight: pressjet.FontWeightBold,
				}}, "Invoice"),
			),
			pressjet.Text(pressjet.TextProps{}, "Billed to ",
				pressjet.Text(pressjet.TextProps{Style: &pressjet.Style{
					FontWeight: pressjet.FontWeightBold,
				}}, "Acme Corp.")),
			pressjet.View(pressjet.ViewProps{Wrap: new(false), Style: &pressjet.Style{
				BorderTopWidth: pressjet.Pt(1), BorderTopColor: "#e5e7eb",
				PaddingTop: pressjet.Pt(8), MarginTop: pressjet.Pt(16),
			}},
				pressjet.View(pressjet.ViewProps{Style: &pressjet.Style{
					FlexDirection: pressjet.FlexDirectionRow,
				}},
					pressjet.Text(pressjet.TextProps{Style: &pressjet.Style{Flex: pressjet.Num(1)}},
						"Design work"),
					pressjet.Text(pressjet.TextProps{Style: &pressjet.Style{
						Width: pressjet.Pt(80), TextAlign: pressjet.TextAlignRight,
					}}, "$1,200.00"),
				),
			),
			pressjet.Text(pressjet.TextProps{Break: new(true)}, "Terms and conditions"),
			pressjet.PageNumber("Page {pageNumber} of {totalPages}", pressjet.PageNumberProps{
				Style: &pressjet.Style{
					Position: pressjet.PositionAbsolute, Bottom: pressjet.Pt(20),
					Right: pressjet.Pt(40), FontSize: pressjet.Pt(8),
				},
			}),
		),
	)
}

// termsFlow builds spec/fixtures/terms.flow.json.
func termsFlow() pressjet.Flow {
	return pressjet.Flow{
		Page:     pressjet.FlowPage{Width: 612, Height: 792, Margin: 48},
		Defaults: pressjet.FlowDefaults{Size: 11, Gap: 6},
		Title:    "Terms",
		Commands: []pressjet.FlowCommand{
			{Type: pressjet.FlowText, Text: "Terms of service", Font: pressjet.FlowFontBold,
				Size: 16, Gap: 12},
			{Type: pressjet.FlowText, Text: "These terms apply to every order."},
			{Type: pressjet.FlowSpace, Amount: 12},
			{Type: pressjet.FlowPageBreak},
			{Type: pressjet.FlowText, Text: "Second page"},
		},
		Footer: &pressjet.FlowFooter{
			Text: "Page {pageNumber} of {totalPages}", X: 48, Y: 24, Size: 8,
			Color: pressjet.RGB{0.4, 0.4, 0.4},
		},
	}
}

func readFixture(t *testing.T, name string) []byte {
	t.Helper()
	data, err := os.ReadFile(filepath.Join("..", "..", "spec", "fixtures", name))
	if err != nil {
		t.Fatal(err)
	}
	return data
}

func assertSameJSON(t *testing.T, value any, want []byte) {
	t.Helper()
	got, err := json.Marshal(value)
	if err != nil {
		t.Fatal(err)
	}
	var gotTree, wantTree any
	if err := json.Unmarshal(got, &gotTree); err != nil {
		t.Fatal(err)
	}
	if err := json.Unmarshal(want, &wantTree); err != nil {
		t.Fatal(err)
	}
	if !reflect.DeepEqual(gotTree, wantTree) {
		pretty, _ := json.MarshalIndent(gotTree, "", "  ")
		t.Fatalf("built JSON differs from the fixture:\n%s", pretty)
	}
}

func TestConformanceInvoiceDocument(t *testing.T) {
	assertSameJSON(t, invoiceDocument(t), readFixture(t, "invoice.document.json"))
}

func TestConformanceTermsFlow(t *testing.T) {
	assertSameJSON(t, termsFlow(), readFixture(t, "terms.flow.json"))
}

// decodeNode reads a document tree into nodes, refusing any property or style key the SDK has
// no field for.
func decodeNode(t *testing.T, data []byte) *pressjet.Node {
	t.Helper()
	var raw struct {
		Type       pressjet.NodeType `json:"type"`
		Properties json.RawMessage   `json:"properties"`
		Children   []json.RawMessage `json:"children"`
	}
	if err := json.Unmarshal(data, &raw); err != nil {
		t.Fatal(err)
	}
	node := &pressjet.Node{Type: raw.Type, Children: []any{}}
	decoder := json.NewDecoder(bytes.NewReader(raw.Properties))
	decoder.DisallowUnknownFields()
	if err := decoder.Decode(&node.Properties); err != nil {
		t.Fatalf("%s properties %s: %v", raw.Type, raw.Properties, err)
	}
	for _, child := range raw.Children {
		var text string
		if json.Unmarshal(child, &text) == nil {
			node.Children = append(node.Children, text)
			continue
		}
		node.Children = append(node.Children, decodeNode(t, child))
	}
	return node
}

// TestConformanceLeaseDocument reads spec/fixtures/lease.document.json, which uses the
// pagination, structure and conformance properties, into typed nodes and writes it back.
func TestConformanceLeaseDocument(t *testing.T) {
	fixture := readFixture(t, "lease.document.json")
	assertSameJSON(t, decodeNode(t, fixture), fixture)
}
