package pressjet_test

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
	"time"

	pressjet "github.com/tonysantana1492/pressjet/sdks/go"
)

// integrationClient returns a client for PRESSJET_TEST_URL, or skips the test.
func integrationClient(t *testing.T, opts ...pressjet.Option) *pressjet.Client {
	t.Helper()
	url, key := os.Getenv("PRESSJET_TEST_URL"), os.Getenv("PRESSJET_TEST_API_KEY")
	if url == "" || key == "" {
		t.Skip("set PRESSJET_TEST_URL and PRESSJET_TEST_API_KEY to run integration tests")
	}
	return pressjet.NewClient(append([]pressjet.Option{
		pressjet.WithBaseURL(url), pressjet.WithAPIKey(key),
	}, opts...)...)
}

var pngMagic = []byte("\x89PNG\r\n\x1a\n")

func assertPDF(t *testing.T, pdf []byte) {
	t.Helper()
	if !bytes.HasPrefix(pdf, []byte("%PDF-")) {
		t.Fatalf("not a PDF: %q", pdf[:min(len(pdf), 16)])
	}
}

func TestIntegration(t *testing.T) {
	client := integrationClient(t)
	ctx := context.Background()

	health, err := client.Health(ctx)
	if err != nil || health.Status != "ok" || health.Version == "" {
		t.Fatalf("health %+v, %v", health, err)
	}

	info, err := client.Info(ctx)
	if err != nil || info.Name != "pressjet" || info.ProtocolVersion != 1 ||
		len(info.Operations) == 0 || info.Limits.MaxPages == 0 {
		t.Fatalf("info %+v, %v", info, err)
	}

	invoice, err := client.Generate(ctx, invoiceDocument(t))
	if err != nil {
		t.Fatal(err)
	}
	assertPDF(t, invoice)

	t.Run("check", func(t *testing.T) {
		sound, err := client.Check(ctx, invoiceDocument(t))
		if err != nil || !sound.OK {
			t.Fatalf("invoice check %+v, %v", sound, err)
		}
		report, err := client.Check(ctx, json.RawMessage(readFixture(t, "defects.document.json")))
		if err != nil {
			t.Fatal(err)
		}
		var want pressjet.CheckResult
		if err := json.Unmarshal(readFixture(t, "defects.report.json"), &want); err != nil {
			t.Fatal(err)
		}
		if !reflect.DeepEqual(*report, want) {
			t.Fatalf("report\n%+v\nwant\n%+v", *report, want)
		}
	})

	t.Run("fonts and anchors", func(t *testing.T) {
		face, err := os.ReadFile(filepath.Join("..", "..", "crates", "pressjet-engine", "fonts",
			"Archivo_700Bold.ttf"))
		if err != nil {
			t.Fatal(err)
		}
		doc := pressjet.Document(pressjet.DocumentProps{Title: "Lease", Lang: "en"},
			pressjet.Page(pressjet.PageProps{Size: "A4 landscape"},
				pressjet.Text(pressjet.TextProps{
					ID: "title", Role: pressjet.RoleHeading, Level: 1, KeepWithNext: new(true),
					Style: &pressjet.Style{FontFamily: "Brand, Archivo", FontWeight: pressjet.FontWeightBold},
				}, "Pet Addendum"),
				pressjet.Text(pressjet.TextProps{KeepTogether: new(true)}, "Terms")))
		brand := pressjet.WithFonts(pressjet.Font{Family: "Brand", Weight: 700, Src: face})
		pdf, err := client.Generate(ctx, doc, brand)
		if err != nil {
			t.Fatal(err)
		}
		assertPDF(t, pdf)
		report, err := client.Check(ctx, doc, brand)
		if err != nil || !report.OK || len(report.Anchors) != 1 || report.Anchors[0].ID != "title" ||
			report.Anchors[0].Page != 1 || report.Pages[0].Width <= report.Pages[0].Height {
			t.Fatalf("report %+v, %v", report, err)
		}
	})

	t.Run("check HTML", func(t *testing.T) {
		report, err := client.CheckHTML(ctx, `<p>Lease</p><script>x()</script><img src="logo.png">`,
			&pressjet.HTMLOptions{Lang: "en"})
		if err != nil {
			t.Fatal(err)
		}
		codes := map[string]bool{}
		for _, diagnostic := range report.Diagnostics {
			codes[diagnostic.Code] = true
		}
		if report.OK || !codes[pressjet.DiagnosticIgnoredHTML] ||
			!codes[pressjet.DiagnosticMissingResource] {
			t.Fatalf("unexpected report %+v", report)
		}
	})

	t.Run("preview", func(t *testing.T) {
		preview, err := client.Preview(ctx, invoiceDocument(t), &pressjet.RasterOptions{Scale: 0.5})
		if err != nil {
			t.Fatal(err)
		}
		assertPDF(t, preview.PDF)
		if preview.TotalPages != 2 || len(preview.Pages) != 2 {
			t.Fatalf("%d pages, %d images; the break should make 2", preview.TotalPages,
				len(preview.Pages))
		}
		page := preview.Pages[0]
		if page.PageNumber != 1 || page.Width == 0 || !bytes.HasPrefix(page.PNG, pngMagic) {
			t.Fatalf("unexpected page %d %dx%d", page.PageNumber, page.Width, page.Height)
		}
	})

	t.Run("draw", func(t *testing.T) {
		pdf, err := client.Draw(ctx, termsFlow(), invoice)
		if err != nil {
			t.Fatal(err)
		}
		assertPDF(t, pdf)
		raster, err := client.Rasterize(ctx, pdf, &pressjet.RasterOptions{Scale: 0.25})
		if err != nil {
			t.Fatal(err)
		}
		if raster.TotalPages != 4 {
			t.Fatalf("%d pages, want 2 drawn + 2 appended", raster.TotalPages)
		}
	})

	t.Run("merge", func(t *testing.T) {
		pdf, err := client.Merge(ctx, invoice, invoice)
		if err != nil {
			t.Fatal(err)
		}
		assertPDF(t, pdf)
		raster, err := client.Rasterize(ctx, pdf, &pressjet.RasterOptions{Scale: 0.25, MaximumPages: 1})
		if err != nil {
			t.Fatal(err)
		}
		if raster.TotalPages != 4 || len(raster.Pages) != 1 {
			t.Fatalf("%d pages, %d images", raster.TotalPages, len(raster.Pages))
		}
	})

	t.Run("rasterize", func(t *testing.T) {
		raster, err := client.Rasterize(ctx, invoice, nil)
		if err != nil {
			t.Fatal(err)
		}
		if raster.TotalPages != 2 || !bytes.HasPrefix(raster.Pages[1].PNG, pngMagic) {
			t.Fatalf("unexpected raster with %d pages", raster.TotalPages)
		}
	})

	t.Run("sign", func(t *testing.T) {
		signed, err := client.Sign(ctx, invoice, pressjet.SignatureDetails{
			Name: "Pressjet Go SDK", Reason: "Integration test", SigningTime: time.Now(),
		})
		if err != nil {
			t.Fatal(err)
		}
		assertPDF(t, signed)
		if len(signed) <= len(invoice) || !bytes.Contains(signed, []byte("/ByteRange")) {
			t.Fatal("the answer does not look signed")
		}
	})

	t.Run("invalid document", func(t *testing.T) {
		broken := pressjet.Document(pressjet.DocumentProps{},
			pressjet.Page(pressjet.PageProps{}, "a string is not a block"))
		_, err := client.Generate(ctx, broken)
		var problem *pressjet.Error
		if !errors.As(err, &problem) || problem.Code != pressjet.CodeInvalidDocument {
			t.Fatalf("unexpected error %v", err)
		}
		if !strings.Contains(problem.Detail, "/children/") || problem.RequestID == "" ||
			problem.Status < 400 || problem.Status >= 500 {
			t.Fatalf("unexpected problem %+v", problem)
		}
	})

	t.Run("unauthorized", func(t *testing.T) {
		wrong := integrationClient(t, pressjet.WithAPIKey("pj_sk_wrong_0000000000000000000000000000"))
		_, err := wrong.Generate(ctx, invoiceDocument(t))
		var problem *pressjet.Error
		if !errors.As(err, &problem) || problem.Code != pressjet.CodeUnauthorized ||
			problem.Status != 401 || pressjet.IsRetryable(err) {
			t.Fatalf("unexpected error %v", err)
		}
	})
}
