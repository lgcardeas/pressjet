import { document, page, text, view } from "pressjet";

const row = (label: string, amount: string) =>
  view(
    {
      role: "row",
      style: {
        flexDirection: "row",
        justifyContent: "space-between",
        paddingVertical: 6,
        borderBottomWidth: 0.5,
        borderColor: "#d1d5db",
      },
    },
    text({ role: "headerCell" }, label),
    text({ role: "cell" }, amount),
  );

export default document(
  {
    title: "Annual statement",
    lang: "en-US",
    created: new Date("2026-11-29T00:00:00Z"),
    conformance: ["pdf-a-2b", "pdf-ua-1"],
  },
  page(
    {
      size: "420pt 220pt",
      style: { padding: 28, fontFamily: "Archivo", fontSize: 10 },
    },
    text(
      {
        role: "heading",
        level: 1,
        style: { fontSize: 18, fontWeight: 700, marginBottom: 8 },
      },
      "Annual statement",
    ),
    text(
      {},
      "Tagged for screen readers and archived with its fonts, " +
        "color profile and metadata.",
    ),
    view(
      { role: "table", style: { marginTop: 14 } },
      row("Rent paid", "$24,000.00"),
      row("Deposit held", "$2,000.00"),
    ),
  ),
);
