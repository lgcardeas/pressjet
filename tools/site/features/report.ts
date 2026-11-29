import { document, page, text, view } from "pressjet";

// Two mistakes the report finds before anything is printed.
export default document(
  { title: "Delivery note" },
  page(
    {
      size: "420pt 200pt",
      style: { padding: 28, fontFamily: "Archivo", fontSize: 10 },
    },
    view(
      { style: { flexDirection: "row", gap: 10 } },
      text({ style: { width: 60, fontWeight: 700 } }, "Consignee"),
      // Too narrow for its words.
      text(
        { style: { width: 60 } },
        "Northwind‑Transcontinental Logistics",
      ),
    ),
    // An emoji no embedded font can draw.
    text({ style: { marginTop: 12 } }, "Temperature: 4 ℃ ✓ 🚚"),
  ),
);
