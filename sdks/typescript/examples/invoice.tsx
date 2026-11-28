// Renders an invoice written in JSX to examples/out/invoice-jsx.pdf.
// The JSX needs `"jsx": "react-jsx"` and `"jsxImportSource": "pressjet"` in tsconfig.json.
//
//   pnpm build && pnpm exec tsc -p examples/tsconfig.json && node examples/out/invoice.js
import { mkdirSync, writeFileSync } from "node:fs";
import { Document, Page, PageNumber, Pressjet, Text, View, type PressjetElement } from "pressjet";

interface Line {
  description: string;
  amount: number;
}

function LineRow({ line }: { line: Line }): PressjetElement {
  return (
    <View
      wrap={false}
      style={{ flexDirection: "row", paddingTop: 8, borderTopWidth: 1, borderTopColor: "#e5e7eb" }}
    >
      <Text style={{ flex: 1 }}>{line.description}</Text>
      <Text style={{ width: 80, textAlign: "right" }}>${line.amount.toFixed(2)}</Text>
    </View>
  );
}

function Invoice({
  customer,
  lines,
  paid,
}: {
  customer: string;
  lines: Line[];
  paid: boolean;
}): PressjetElement {
  return (
    <Document title="Invoice INV-002" author="Example Co.">
      <Page size="LETTER" style={{ padding: 40, fontFamily: "Helvetica", fontSize: 10 }}>
        <Text style={{ fontSize: 20, fontWeight: "bold", marginBottom: 16 }}>Invoice</Text>
        <Text>
          Billed to <Text style={{ fontWeight: "bold" }}>{customer}</Text>
        </Text>
        {lines.map((line) => (
          <LineRow key={line.description} line={line} />
        ))}
        {paid && <Text style={{ marginTop: 16, color: "#047857" }}>Paid, thank you.</Text>}
        <PageNumber style={{ position: "absolute", bottom: 20, right: 40, fontSize: 8 }} />
      </Page>
    </Document>
  );
}

const pdf = await new Pressjet().generate(
  <Invoice customer="Acme Corp." paid lines={[{ description: "Design work", amount: 1200 }]} />,
);
mkdirSync(new URL("./", import.meta.url), { recursive: true });
writeFileSync(new URL("./invoice-jsx.pdf", import.meta.url), pdf);
console.log(`Wrote examples/out/invoice-jsx.pdf (${pdf.byteLength} bytes)`);
