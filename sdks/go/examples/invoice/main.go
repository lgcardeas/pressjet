// Command invoice renders a small invoice with Pressjet and writes it to invoice.pdf.
//
//	PRESSJET_URL=http://localhost:8080 PRESSJET_API_KEY=pj_sk_... go run ./examples/invoice
package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"time"

	pressjet "github.com/tonysantana1492/pressjet/sdks/go"
)

type line struct {
	description string
	amount      string
}

func main() {
	lines := []line{{"Design work", "$1,200.00"}, {"Hosting", "$40.00"}}

	rows := make([]*pressjet.Node, 0, len(lines))
	for _, item := range lines {
		rows = append(rows, pressjet.View(pressjet.ViewProps{Style: &pressjet.Style{
			FlexDirection: pressjet.FlexDirectionRow, PaddingVertical: pressjet.Pt(4),
		}},
			pressjet.Text(pressjet.TextProps{Style: &pressjet.Style{Flex: pressjet.Num(1)}}, item.description),
			pressjet.Text(pressjet.TextProps{Style: &pressjet.Style{
				Width: pressjet.Pt(80), TextAlign: pressjet.TextAlignRight,
			}}, item.amount),
		))
	}

	doc := pressjet.Document(pressjet.DocumentProps{Title: "Invoice INV-001", Author: "Pressjet"},
		pressjet.Page(pressjet.PageProps{Size: pressjet.A4, Style: &pressjet.Style{
			Padding: pressjet.Pt(40), FontFamily: pressjet.FontHelvetica, FontSize: pressjet.Pt(10),
		}},
			pressjet.Text(pressjet.TextProps{Style: &pressjet.Style{
				FontSize: pressjet.Pt(20), FontWeight: pressjet.FontWeightBold, MarginBottom: pressjet.Pt(16),
			}}, "Invoice"),
			pressjet.Text(pressjet.TextProps{}, "Billed to ",
				pressjet.Text(pressjet.TextProps{Style: &pressjet.Style{FontWeight: pressjet.FontWeightBold}},
					"Acme Corp.")),
			pressjet.View(pressjet.ViewProps{Wrap: pressjet.Bool(false), Style: &pressjet.Style{
				MarginTop: pressjet.Pt(16), BorderTopWidth: pressjet.Pt(1), BorderTopColor: "#e5e7eb",
			}}, rows),
			pressjet.PageNumber("Page {pageNumber} of {totalPages}", pressjet.PageNumberProps{
				Style: &pressjet.Style{
					Position: pressjet.PositionAbsolute, Bottom: pressjet.Pt(20), Right: pressjet.Pt(40),
					FontSize: pressjet.Pt(8),
				},
			}),
		),
	)

	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()

	client := pressjet.NewClient()
	pdf, err := client.Generate(ctx, doc)
	if err != nil {
		var problem *pressjet.Error
		if errors.As(err, &problem) {
			log.Fatalf("Pressjet refused the document: %s", problem)
		}
		log.Fatal(err)
	}
	if err := os.WriteFile("invoice.pdf", pdf, 0o644); err != nil {
		log.Fatal(err)
	}
	fmt.Printf("wrote invoice.pdf (%d bytes)\n", len(pdf))
}
