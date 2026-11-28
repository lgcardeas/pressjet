import { document, image, page, pageNumber, text, view, type DocumentNode } from "pressjet";
import { INVOICE_PNG } from "./fixtures.js";

/** Builds `spec/fixtures/invoice.document.json` with the builders, as `docs/sdk-design.md` lists. */
export function buildInvoice(): DocumentNode {
  return document(
    { title: "Invoice INV-001", author: "Pressjet" },
    page(
      { size: "A4", style: { padding: 40, fontFamily: "Helvetica", fontSize: 10, color: "#111827" } },
      view(
        { fixed: true, style: { flexDirection: "row", justifyContent: "space-between", marginBottom: 24 } },
        image({ src: INVOICE_PNG, style: { width: 48, height: 48 } }),
        text({ style: { fontSize: 20, fontWeight: "bold" } }, "Invoice"),
      ),
      text({}, "Billed to ", text({ style: { fontWeight: "bold" } }, "Acme Corp.")),
      view(
        {
          wrap: false,
          style: { borderTopWidth: 1, borderTopColor: "#e5e7eb", paddingTop: 8, marginTop: 16 },
        },
        view(
          { style: { flexDirection: "row" } },
          text({ style: { flex: 1 } }, "Design work"),
          text({ style: { width: 80, textAlign: "right" } }, "$1,200.00"),
        ),
      ),
      text({ break: true }, "Terms and conditions"),
      pageNumber("Page {pageNumber} of {totalPages}", {
        style: { position: "absolute", bottom: 20, right: 40, fontSize: 8 },
      }),
    ),
  );
}
