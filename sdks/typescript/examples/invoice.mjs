// Renders an invoice to examples/out/invoice.pdf with the builders.
//
//   PRESSJET_URL=http://localhost:8080 PRESSJET_API_KEY=pj_sk_... node examples/invoice.mjs
import { mkdirSync, writeFileSync } from "node:fs";
import { Pressjet, PressjetError, document, page, pageNumber, text, view } from "pressjet";

const lines = [
  { description: "Design work", amount: 1200 },
  { description: "Hosting (12 months)", amount: 240 },
];
const money = (amount) => `$${amount.toFixed(2)}`;
const total = lines.reduce((sum, line) => sum + line.amount, 0);

const invoice = document(
  { title: "Invoice INV-001", author: "Example Co." },
  page(
    { size: "A4", style: { padding: 40, fontFamily: "Helvetica", fontSize: 10, color: "#111827" } },
    view(
      { style: { flexDirection: "row", justifyContent: "space-between", marginBottom: 24 } },
      text({ style: { fontSize: 20, fontWeight: "bold" } }, "Invoice"),
      text({}, "INV-001"),
    ),
    text({}, "Billed to ", text({ style: { fontWeight: "bold" } }, "Acme Corp.")),
    lines.map((line) =>
      view(
        {
          wrap: false,
          style: { flexDirection: "row", paddingTop: 8, borderTopWidth: 1, borderTopColor: "#e5e7eb" },
        },
        text({ style: { flex: 1 } }, line.description),
        text({ style: { width: 80, textAlign: "right" } }, money(line.amount)),
      ),
    ),
    text({ style: { marginTop: 16, textAlign: "right", fontWeight: "bold" } }, "Total ", money(total)),
    pageNumber("Page {pageNumber} of {totalPages}", {
      style: { position: "absolute", bottom: 20, right: 40, fontSize: 8 },
    }),
  ),
);

const pressjet = new Pressjet();
try {
  const pdf = await pressjet.generate(invoice);
  mkdirSync(new URL("./out/", import.meta.url), { recursive: true });
  writeFileSync(new URL("./out/invoice.pdf", import.meta.url), pdf);
  console.log(`Wrote examples/out/invoice.pdf (${pdf.byteLength} bytes)`);
} catch (error) {
  if (error instanceof PressjetError) {
    console.error(`Pressjet refused the document: ${error.message}`);
    process.exitCode = 1;
  } else {
    throw error;
  }
}
