import { Document, Image, Page, PageNumber, Text, View, type PressjetElement } from "pressjet";
import { INVOICE_PNG } from "./fixtures.js";

/** Builds `spec/fixtures/invoice.document.json` with JSX. */
export function InvoiceJsx(): PressjetElement {
  return (
    <Document title="Invoice INV-001" author="Pressjet">
      <Page size="A4" style={{ padding: 40, fontFamily: "Helvetica", fontSize: 10, color: "#111827" }}>
        <View fixed style={{ flexDirection: "row", justifyContent: "space-between", marginBottom: 24 }}>
          <Image src={INVOICE_PNG} style={{ width: 48, height: 48 }} />
          <Text style={{ fontSize: 20, fontWeight: "bold" }}>Invoice</Text>
        </View>
        <Text>
          Billed to <Text style={{ fontWeight: "bold" }}>Acme Corp.</Text>
        </Text>
        <View
          wrap={false}
          style={{ borderTopWidth: 1, borderTopColor: "#e5e7eb", paddingTop: 8, marginTop: 16 }}
        >
          <View style={{ flexDirection: "row" }}>
            <Text style={{ flex: 1 }}>Design work</Text>
            <Text style={{ width: 80, textAlign: "right" }}>$1,200.00</Text>
          </View>
        </View>
        <Text break>Terms and conditions</Text>
        <PageNumber
          template="Page {pageNumber} of {totalPages}"
          style={{ position: "absolute", bottom: 20, right: 40, fontSize: 8 }}
        />
      </Page>
    </Document>
  );
}
