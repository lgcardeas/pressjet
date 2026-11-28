// Fixtures are deterministic; the standard SDK builders supply an independent expected tree.
import { document, page, text, view } from "../../../sdks/typescript/dist/esm/index.js";

const pageProps = { size: "A4", style: { padding: 40, fontSize: 11 } };
const titleProps = { style: { fontSize: 18, marginBottom: 12 } };
const rowProps = { style: { flexDirection: "row", gap: 8, paddingVertical: 3 } };
const idProps = { style: { width: 80 } };
const nameProps = { style: { flex: 1 } };
const costProps = { style: { width: 72, textAlign: "right" } };
const paragraphProps = { style: { marginBottom: 10 } };

function ledger(data) {
  return document(
    {},
    data.pages.map((group) =>
      page(
        pageProps,
        text(titleProps, group.title),
        group.rows.map((row) =>
          view(rowProps, text(idProps, row.id), text(nameProps, row.label), text(costProps, row.cost)),
        ),
      ),
    ),
  );
}

function prose(data) {
  return document(
    {},
    data.pages.map((group) =>
      page(
        pageProps,
        text(titleProps, group.title),
        group.paragraphs.map((paragraph) => text(paragraphProps, paragraph.body)),
      ),
    ),
  );
}

const field = (key) => ["field", key];
const each = (key, node) => ["each", key, node];
const cell = (properties, key) => ["text", properties, field(key)];
const boundLedger = {
  v: 1,
  root: [
    "document",
    each("pages", [
      "page",
      pageProps,
      cell(titleProps, "title"),
      each("rows", [
        "view",
        rowProps,
        cell(idProps, "id"),
        cell(nameProps, "label"),
        cell(costProps, "cost"),
      ]),
    ]),
  ],
};
const boundProse = {
  v: 1,
  root: [
    "document",
    each("pages", [
      "page",
      pageProps,
      cell(titleProps, "title"),
      each("paragraphs", cell(paragraphProps, "body")),
    ]),
  ],
};

export function compact(node) {
  if (typeof node === "string") return node;
  const result = [node.type];
  if (Object.keys(node.properties).length) result.push(node.properties);
  return result.concat(node.children.map(compact));
}

const materials = [
  "recycled glass",
  "reclaimed wood",
  "cotton cloth",
  "cast aluminum",
  "natural cork",
  "stainless steel",
  "sheet copper",
];
const areas = [
  "packing",
  "assembly",
  "inspection",
  "calibration",
  "dispatch",
  "receiving",
  "cleaning",
  "finishing",
];
const factors = [
  "humidity",
  "cycle time",
  "ambient temperature",
  "vibration",
  "visible residue",
  "surface wear",
];
const recommendations = [
  "record the reading twice",
  "repeat the baseline check",
  "flag the unit for review",
  "document the change in the log",
  "photograph the reference surface",
];

function ledgerData(n) {
  return {
    pages: Array.from({ length: n }, (_, i) => ({
      title: "Dispatch " + String(i + 1).padStart(3, "0"),
      rows: Array.from({ length: 12 }, (_, j) => {
        const k = i * 12 + j;
        return {
          id: "SKU-" + String(k + 1).padStart(5, "0"),
          label: materials[k % materials.length] + " for " + areas[k % areas.length],
          cost: "$" + ((((k * 73) % 5500) + 83) / 100).toFixed(2),
        };
      }),
    })),
  };
}

function proseData(n) {
  // Unique synthetic text stands in for model-written text. The prompt only receives topic cues.
  const topics = Array.from({ length: n }, (_, i) => ({
    title: "Field report " + String(i + 1).padStart(3, "0"),
    material: materials[i % materials.length],
    area: areas[Math.floor(i / materials.length) % areas.length],
    factor: factors[Math.floor(i / (areas.length * materials.length)) % factors.length],
  }));
  const data = {
    pages: topics.map(({ title, material, area, factor }, i) => ({
      title,
      paragraphs: Array.from({ length: 4 }, (_, j) => {
        const recommendation = recommendations[(i + j) % recommendations.length];
        const sample = String(i * 4 + j + 1).padStart(4, "0");
        const specimen = materials[(i + j + 2) % materials.length];
        return {
          body: `Sample ${sample} paired ${material} with ${specimen} in the ${area} room. The operator checked ${factor} before adjusting the fixture and kept both readings with the sample. For the next shift, ${recommendation} before moving the material. That sequence lets a second operator compare the result with the original observation.`,
        };
      }),
    })),
  };
  return { data, topics };
}

function builderSource() {
  const props = { pageProps, titleProps, rowProps, idProps, nameProps, costProps };
  const declarations = Object.entries(props)
    .map(([name, value]) => `const ${name}=${JSON.stringify(value)};`)
    .join("\n");
  return (
    'import { document,page,view,text } from "pressjet";\n' +
    declarations +
    "\nexport default " +
    ledger.toString()
  );
}

const nativeGuide =
  'Return minified JSON only. A native node is {"type":"document|page|text|view","properties":{},"children":[]}. Document contains pages; pages and views hold text or views. Text children are strings. Put styles inside properties.style; page size is properties.size. Example: {"type":"document","properties":{},"children":[{"type":"page","properties":{},"children":[{"type":"text","properties":{},"children":["Hello"]}]}]}.';
const compactGuide =
  'Return minified JSON only: {"v":1,"root":NODE}. NODE is ["document"|"page"|"text"|"view",optionalNativeProperties,...children]. Document contains pages; pages and views hold text or views. Text children are strings. Styles are inside properties.style; page size is properties.size. Example: {"v":1,"root":["document",["page",["text","Hello"]]]}.';
const bindingsGuide =
  ' A child ["each","list",NODE] repeats NODE over the current record’s list. Inside text, ["field","key"] inserts a scalar from the current record. Example: {"v":1,"root":["document",["each","pages",["page",["text",["field","title"]]]]]}.';
const builderGuide =
  'Return only an ES module that imports document, page, text and view from "pressjet". Export a default function receiving the application data. Each builder accepts native properties then variadic children; arrays are flattened. Example: export default data => document({},data.pages.map(p=>page({},text({},p.title)))); Place styles in properties.style.';

const layoutBrief =
  "Use A4 with 40pt padding and 11pt text. The heading uses 18pt type and 12pt bottom margin.";
const ledgerBrief =
  layoutBrief +
  " One page per dispatch. Print its title then every row in order, with id, label and cost across a row (gap 8, vertical padding 3). Column widths: 80pt, flex 1, 72pt right-aligned. Copy all values exactly.";
const proseBrief =
  layoutBrief +
  " Produce one field report per topic, in the given order. Use the supplied titles and write four original observational paragraphs of approximately 50 words per topic. Put 10pt bottom margin on each paragraph.";
const sourceSample = JSON.stringify(ledgerData(1).pages.map((p) => ({ title: p.title, rows: [p.rows[0]] })));
const dataContract =
  "The application supplies {pages:[{title:string,rows:[{id:string,label:string,cost:string}]}]}. Example pages: " +
  sourceSample;
const dataGuide =
  'Return minified JSON records for the application template. Example: {"pages":[{"title":"Field report 001","paragraphs":[{"body":"A complete paragraph."}]}]}.';
const join = (...parts) => parts.join("\n");

export function workload(name, count) {
  let data, expected, bound, task, protocols;
  if (name === "ledger") {
    data = ledgerData(count);
    expected = ledger(data);
    bound = boundLedger;
    task = ledgerBrief;
    const full = "Source records:\n" + JSON.stringify(data);
    protocols = [
      ["native-inline", join(task, nativeGuide, full), JSON.stringify(expected)],
      ["compact-inline", join(task, compactGuide, full), JSON.stringify({ v: 1, root: compact(expected) })],
      ["bound-external", join(task, compactGuide, bindingsGuide, dataContract), JSON.stringify(bound)],
      ["builder-external", join(task, builderGuide, dataContract), builderSource()],
      ["bound-read-all", join(task, compactGuide, bindingsGuide, dataContract, full), JSON.stringify(bound)],
    ];
  } else {
    const authored = proseData(count);
    data = authored.data;
    expected = prose(data);
    bound = boundProse;
    task = join(proseBrief, "Topics in order:\n" + JSON.stringify(authored.topics));
    protocols = [
      ["native-inline", join(task, nativeGuide), JSON.stringify(expected)],
      ["compact-inline", join(task, compactGuide), JSON.stringify({ v: 1, root: compact(expected) })],
      [
        "bound-and-content",
        join(
          task,
          compactGuide,
          bindingsGuide,
          dataGuide,
          'Return one JSON object with "template" and "data".',
        ),
        JSON.stringify({ template: bound, data }),
      ],
      ["content-only", join(task, dataGuide), JSON.stringify(data)],
    ];
    const calls = [];
    const { topics } = authored;
    for (let i = 0; i < count; i += 4) {
      const prompt = join(
        proseBrief,
        "Topics in order:\n" + JSON.stringify(topics.slice(i, i + 4)),
        dataGuide,
      );
      calls.push([prompt, JSON.stringify({ pages: data.pages.slice(i, i + 4) })]);
    }
    protocols.push(["content-only-batched", calls]);
  }
  return { data, expected, bound, inline: { v: 1, root: compact(expected) }, protocols };
}
