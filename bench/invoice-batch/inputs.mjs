import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import {
  invoiceBatchData,
  invoiceBatchLayout,
} from "../../web/assets/invoice-batch.js";
import { expandTemplate } from "../../sdks/typescript/dist/esm/template.js";

const [output, pages] = process.argv.slice(2);
const count = Number(pages);
if (!output || ![20, 200].includes(count)) {
  throw new Error(
    "Usage: node bench/invoice-batch/inputs.mjs <output-directory> <20|200>",
  );
}
const folder = resolve(output);
mkdirSync(folder, { recursive: true });
const readAsset = (name) =>
  JSON.parse(
    readFileSync(new URL("../../web/assets/" + name, import.meta.url), "utf8"),
  );
const sample = readAsset("examples.json").find(
  (example) => example.kind === "invoice",
);
const logo = readAsset("invoice-batch-mark.json");
const layout = invoiceBatchLayout(count, sample, logo, expandTemplate);
writeFileSync(
  resolve(folder, `invoice-batch-${count}.json`),
  JSON.stringify({ version: 1, layout }),
);
writeFileSync(
  resolve(folder, "logo.png"),
  Buffer.from(logo.split(",")[1], "base64"),
);
writeFileSync(
  resolve(folder, `invoice-batch-expected-${count}.json`),
  JSON.stringify(
    Array.from({ length: count }, (_, index) =>
      invoiceBatchData(sample, index),
    ),
  ),
);
const escape = (s) =>
  s
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const styles = (style) =>
  Object.entries(style)
    .map(([k, v]) => {
      const name =
        {
          paddingVertical: "padding-block",
          paddingHorizontal: "padding-inline",
        }[k] ?? k.replace(/[A-Z]/g, (m) => "-" + m.toLowerCase());
      return (
        name +
        ":" +
        v +
        (typeof v === "number" && k !== "lineHeight" ? "pt" : "")
      );
    })
    .join(";");
function render(node, pageNumber) {
  const html = node.children
    .map((c) => (typeof c === "string" ? escape(c) : render(c, pageNumber)))
    .join("");
  const css = styles(node.properties.style || {});
  if (node.type === "text") {
    const number = node.properties.pageNumberText;
    const value = number
      ? escape(
          number
            .replace("{pageNumber}", pageNumber)
            .replace("{totalPages}", count),
        )
      : html;
    return `<div style="${css}">${value}</div>`;
  }
  if (node.type === "image")
    return `<img alt="" src="logo.png" style="${css}">`;
  if (node.type === "page") return `<section>${html}</section>`;
  return `<div style="${node.properties.style?.flexDirection ? "display:flex;" : ""}${css}">${html}</div>`;
}
writeFileSync(
  resolve(folder, `invoice-batch-${count}.html`),
  `<!doctype html><html lang="en"><head><title>North Quay Supply · Invoice batch</title><meta charset="utf-8"><style>
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font: 10pt Arial, sans-serif; color: #202020; }
section { position: relative; height: 296mm; padding: 38pt; break-after: page; }
section:last-child { break-after: auto; }
img { display: block; }
</style></head><body>${layout.children.map((page, index) => render(page, index + 1)).join("")}</body></html>`,
);
