import { barcode, document, page, text, view, type DocumentNode } from "pressjet";

/** Builds `spec/fixtures/verified.document.json` with the builders. */
export function buildVerified(): DocumentNode {
  return document(
    {
      title: "Residential lease OH-2026-0417",
      lang: "en-US",
      verification: {
        id: "OH-2026-0417",
        url: "https://verify.example/check",
        format: "qr",
        position: "bottom-right",
        size: 60,
        caption: true,
      },
    },
    page(
      { size: "LETTER", style: { padding: 72, fontSize: 10 } },
      view(
        { style: { flexDirection: "row", gap: 24, alignItems: "flex-end", marginBottom: 20 } },
        barcode({
          format: "qr",
          value: "https://verify.example/lease/OH-2026-0417",
          errorCorrection: "Q",
          style: { width: 90 },
          alt: "Link to the lease",
        }),
        barcode({
          format: "pdf417",
          value: "OH-2026-0417|1847 Larkspur Ct|{pageNumber}/{totalPages}",
          errorCorrection: 3,
          columns: 6,
          style: { width: 200, height: 60 },
        }),
        barcode({ format: "datamatrix", value: "OH-2026-0417", style: { width: 60 } }),
        barcode({
          format: "code128",
          value: "OH-2026-0417",
          style: { width: 180, height: 40, color: "#1F2937" },
        }),
      ),
      text(
        { role: "paragraph" },
        "The Tenant shall pay the Rent in full on or before the first day of each month.",
      ),
    ),
  );
}
