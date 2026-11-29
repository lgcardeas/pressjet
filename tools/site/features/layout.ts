import { document, page, text, view } from "pressjet";

const line = (item: string, amount: string) =>
  view(
    {
      style: {
        flexDirection: "row",
        paddingVertical: 7,
        borderBottomWidth: 0.5,
        borderColor: "#d1d5db",
      },
    },
    text({ style: { flex: 1 } }, item),
    text({}, amount),
  );

export default document(
  { title: "Invoice 1042" },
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
    view(
      {
        style: {
          flexDirection: "row",
          justifyContent: "space-between",
          alignItems: "flex-end",
        },
      },
      text(
        { style: { fontSize: 22, fontWeight: 700 } },
        "Northwind Haul",
      ),
      text(
        { style: { color: "#6b7280" } },
        "Invoice 1042 · Due Dec 15",
      ),
    ),
    view(
      { style: { marginTop: 18, borderTopWidth: 1.5 } },
      line("Freight, Dallas to Tulsa", "$1,840.00"),
      line("Liftgate and inside delivery", "$185.00"),
    ),
    view(
      {
        style: {
          marginTop: 16,
          alignSelf: "flex-end",
          width: 170,
          padding: 12,
          borderRadius: 6,
          backgroundColor: "#111827",
          color: "#ffffff",
        },
      },
      text({ style: { fontSize: 9 } }, "TOTAL DUE"),
      text({ style: { fontSize: 20, fontWeight: 700 } }, "$2,025.00"),
    ),
  ),
);
