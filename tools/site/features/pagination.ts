import { document, page, pageNumber, text, view } from "pressjet";

const stops = [
  "Dallas",
  "Tulsa",
  "Wichita",
  "Omaha",
  "Des Moines",
  "Kansas City",
  "Springfield",
  "St. Louis",
  "Memphis",
  "Little Rock",
  "Shreveport",
  "Waco",
  "Austin",
  "San Antonio",
];

const row = (cells: string[], header = false) =>
  view(
    {
      style: {
        flexDirection: "row",
        paddingVertical: 5,
        borderBottomWidth: header ? 1.2 : 0.5,
        borderColor: header ? "#1f2937" : "#d1d5db",
      },
    },
    cells.map((cell, index) =>
      text(
        {
          style: {
            flex: index === 0 ? 2 : 1,
            fontWeight: header ? 700 : 400,
          },
        },
        cell,
      ),
    ),
  );

export default document(
  { title: "Route manifest" },
  page(
    {
      size: "300pt 260pt",
      style: {
        padding: 28,
        fontFamily: "Archivo",
        fontSize: 10,
        color: "#1f2937",
      },
    },
    // A fixed node repeats at the top of every page the table reaches.
    view({ fixed: true }, row(["Stop", "Pieces", "Amount"], true)),
    stops.map((stop, index) =>
      row([
        `${index + 1} · ${stop}`,
        `${((index * 7) % 23) + 3} pcs`,
        `$${((index * 137) % 900) + 120}.00`,
      ]),
    ),
    pageNumber("Page {pageNumber} of {totalPages}", {
      style: {
        position: "absolute",
        bottom: 12,
        right: 28,
        fontSize: 8,
        color: "#6b7280",
      },
    }),
  ),
);
