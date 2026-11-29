import { document, page, text } from "pressjet";

export default document(
  { title: "Rate confirmation" },
  page(
    {
      size: "420pt 250pt",
      style: {
        padding: 28,
        fontFamily: "Archivo",
        fontSize: 10,
        color: "#1f2937",
      },
    },
    // Fixed and first: it repeats on every page, behind the content.
    text(
      {
        fixed: true,
        style: {
          position: "absolute",
          top: 60,
          left: 20,
          width: 380,
          textAlign: "center",
          fontSize: 88,
          fontWeight: 700,
          color: "#6b7280",
          opacity: 0.16,
          transform: "rotate(-18deg)",
        },
      },
      "DRAFT",
    ),
    text(
      { style: { fontSize: 20, fontWeight: 700, marginBottom: 10 } },
      "Rate confirmation",
    ),
    text(
      { style: { lineHeight: 1.5, textAlign: "justify" } },
      "Carrier agrees to move one 53 ft dry van load from Dallas, " +
        "TX to Tulsa, OK on December 2 for a flat rate of " +
        "$1,840.00, detention billed after two free hours.",
    ),
    text(
      { style: { marginTop: 12, color: "#6b7280" } },
      "Not valid until both parties sign.",
    ),
  ),
);
