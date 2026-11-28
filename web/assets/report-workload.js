const sections = [
  {
    key: "receiving",
    name: "Inbound receiving",
    metric: "Cartons accepted",
    unit: "cartons",
    owner: "Yard operations",
    items: ["Glass jars", "Flat-pack trays", "Cotton roll", "Shipping sleeves"],
    detail:
      "The receiving team reconciled advance shipment notices against the dock count. Cartons with damaged seals were held for inspection before release.",
    action:
      "Reserve the first dock slot for temperature-sensitive loads and confirm the seal count at handover.",
  },
  {
    key: "inventory",
    name: "Inventory reconciliation",
    metric: "Locations counted",
    unit: "bins",
    owner: "Inventory control",
    items: ["Aluminum housings", "Cork pads", "Box dividers", "Steel fittings"],
    detail:
      "The inventory team checked the physical count against the previous close. Differences were recorded by storage location before the quantities were posted.",
    action:
      "Recount flagged storage locations before releasing the next allocation and retain both count sheets.",
  },
  {
    key: "dispatch",
    name: "Outbound dispatch",
    metric: "Orders prepared",
    unit: "orders",
    owner: "Dispatch desk",
    items: [
      "Retail replenishment",
      "Workshop supplies",
      "Service parts",
      "Sample packs",
    ],
    detail:
      "The dispatch desk assembled orders by carrier window. Each record includes the planned and confirmed quantity and the disposition of any difference.",
    action:
      "Move the final carrier handover fifteen minutes earlier to leave time for the manifest check.",
  },
  {
    key: "quality",
    name: "Quality inspection",
    metric: "Units sampled",
    unit: "units",
    owner: "Quality assurance",
    items: [
      "Closure fit",
      "Label adhesion",
      "Surface finish",
      "Seal integrity",
    ],
    detail:
      "Inspectors compared each sample with the reference lot and recorded deviations. Held units remained in quarantine until the second review was complete.",
    action:
      "Compare the next lot with the reference sample and attach the two readings to the inspection record.",
  },
];

const palette = {
  ink: "#263d34",
  muted: "#526258",
  forest: "#29463b",
  line: "#c9d4c8",
  stripe: "#edf1e9",
  accent: "#a34226",
};

const text = (value, style = {}) => ({
  type: "text",
  properties: { style: { fontSize: 10, color: palette.ink, ...style } },
  children: [String(value)],
});
const box = (style, children) => ({
  type: "view",
  properties: { style },
  children,
});
const label = (value) =>
  text(value, { fontSize: 9, fontWeight: "bold", color: palette.accent });

function tableRow(cells, heading, shaded = false) {
  const widths = [75, 165, 73, 73, 125];
  return box(
    {
      flexDirection: "row",
      paddingVertical: 5,
      paddingHorizontal: 6,
      fontSize: 9,
      color: heading ? "#ffffff" : palette.ink,
      ...(heading && { fontWeight: "bold" }),
      backgroundColor: heading
        ? palette.forest
        : shaded
          ? palette.stripe
          : "#ffffff",
    },
    cells.map((cell, index) => ({
      type: "text",
      properties: { style: { width: widths[index] } },
      children: [String(cell)],
    })),
  );
}

export function reportLayout(pageCount, charts) {
  const pages = Array.from({ length: pageCount }, (_, index) => {
    const section = sections[index % sections.length];
    const number = String(index + 1).padStart(3, "0");
    const rowCount = 8 + (index % 3);
    const rows = Array.from({ length: rowCount }, (_, row) => {
      const expected = 24 + ((index * 31 + row * 17) % 147);
      const difference = (index + row) % 7 === 0 ? 2 + (row % 4) : 0;
      return [
        `OP-${number}-${String(row + 1).padStart(2, "0")}`,
        section.items[row % section.items.length],
        expected,
        expected - difference,
        difference ? "Review" : "Confirmed",
      ];
    });
    const observed = rows.reduce((count, row) => count + row[3], 0);
    const review = rows.filter((row) => row[4] === "Review").length;
    return {
      type: "page",
      properties: { size: "A4", style: { padding: 39 } },
      children: [
        box(
          {
            flexDirection: "row",
            justifyContent: "space-between",
            marginBottom: 17,
          },
          [
            label("NORTH QUAY / OPERATIONS REGISTER"),
            text(`RECORD ${number}`, { fontSize: 9, color: palette.muted }),
          ],
        ),
        text(section.name, {
          fontSize: 30,
          fontWeight: "bold",
          marginBottom: 5,
        }),
        text(
          `Station ${String(1 + (index % 16)).padStart(2, "0")}  /  ${section.owner}  /  ${rowCount} records`,
          { color: palette.muted, marginBottom: 14 },
        ),
        text(section.detail, { fontSize: 11, marginBottom: 16 }),
        box(
          {
            flexDirection: "row",
            justifyContent: "space-between",
            padding: 12,
            backgroundColor: palette.stripe,
            marginBottom: 18,
          },
          [
            box({}, [
              label(section.metric.toUpperCase()),
              text(`${observed} ${section.unit}`, {
                fontSize: 16,
                fontWeight: "bold",
                marginTop: 3,
              }),
            ]),
            box({}, [
              label("RECORDS FOR REVIEW"),
              text(review, { fontSize: 16, fontWeight: "bold", marginTop: 3 }),
            ]),
          ],
        ),
        text("Reference trend · Eight reporting weeks", {
          fontWeight: "bold",
          marginBottom: 7,
        }),
        {
          type: "image",
          properties: {
            src: charts[section.key],
            style: { width: 490, height: 105, marginBottom: 16 },
          },
          children: [],
        },
        text("Reconciliation table", { fontWeight: "bold", marginBottom: 7 }),
        tableRow(
          ["Record ID", "Item or check", "Planned", "Observed", "Disposition"],
          true,
        ),
        ...rows.map((row, index) => tableRow(row, false, index % 2 === 0)),
        box({ padding: 11, marginTop: 14, backgroundColor: "#f5f1e8" }, [
          label("FOLLOW-UP"),
          text(section.action, { marginTop: 4 }),
        ]),
        box(
          {
            position: "absolute",
            left: 39,
            right: 39,
            bottom: 36,
            borderTopWidth: 1,
            borderTopColor: palette.line,
            paddingTop: 8,
            flexDirection: "row",
            justifyContent: "space-between",
          },
          [
            text("SYNTHETIC OPERATIONS DATA · PRESSJET BENCHMARK", {
              fontSize: 8,
              color: palette.muted,
            }),
            text(`Page ${index + 1} of ${pageCount}`, {
              fontSize: 9,
              color: palette.accent,
            }),
          ],
        ),
      ],
    };
  });
  return {
    type: "document",
    properties: { title: "North Quay Operations Register", author: "Pressjet" },
    children: pages,
  };
}
