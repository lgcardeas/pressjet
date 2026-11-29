import { document, page, text } from "pressjet";

export default document(
  {
    title: "Residential lease",
    // A signed code in every page's margin; /v1/verify reads it.
    verification: {
      id: "KY-2026-0001",
      url: "https://verify.example.com/check",
      position: "bottom-right",
    },
  },
  page(
    {
      size: "420pt 250pt",
      style: {
        padding: 28,
        paddingBottom: 76,
        fontFamily: "Archivo",
        fontSize: 10,
      },
    },
    text(
      { style: { fontSize: 18, fontWeight: 700, marginBottom: 10 } },
      "Residential lease KY-2026-0001",
    ),
    text(
      { style: { lineHeight: 1.5, textAlign: "justify" } },
      "The Tenant shall pay the Rent in full on or before the first " +
        "day of each month, without demand or deduction, at the " +
        "address the Landlord names in writing.",
    ),
  ),
);
