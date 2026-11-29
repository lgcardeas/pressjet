import { document, page, text } from "pressjet";

export default document(
  { title: "Typography" },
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
    text(
      { style: { fontSize: 22, fontWeight: 700 } },
      "Archivo Bold 22",
    ),
    text(
      {
        style: {
          fontFamily: "Times-Roman",
          fontSize: 15,
          marginTop: 10,
        },
      },
      "Times-Roman, with ",
      text({ style: { fontStyle: "italic" } }, "italics"),
      " and ",
      text({ style: { textDecoration: "underline" } }, "underlines"),
      ".",
    ),
    text(
      { style: { fontFamily: "Courier", marginTop: 10 } },
      "Courier  0123456789",
    ),
    text(
      {
        style: { textAlign: "justify", lineHeight: 1.5, marginTop: 12 },
      },
      "Justified text keeps an even right edge across every line " +
        "of a paragraph, hyphenating nothing and shrinking no " +
        "letter, so contracts read as they were drafted.",
    ),
  ),
);
