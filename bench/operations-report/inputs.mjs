import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { reportLayout } from "../../web/assets/report-workload.js";

const [output, pages] = process.argv.slice(2);
const count = Number(pages);
if (!output || ![20, 200].includes(count)) {
  throw new Error(
    "Usage: node bench/operations-report/inputs.mjs <output-directory> <20|200>",
  );
}
const folder = resolve(output);
mkdirSync(folder, { recursive: true });
const charts = JSON.parse(
  readFileSync(
    new URL("../../web/assets/report-charts.json", import.meta.url),
    "utf8",
  ),
);
const layout = reportLayout(count, charts);
writeFileSync(
  resolve(folder, `pressjet-rich-${count}.json`),
  JSON.stringify({ version: 1, layout }),
);
const escape = (s) =>
  s
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const keys = Object.fromEntries(
  Object.entries(charts).map(([key, value]) => [value, key]),
);
for (const [key, chart] of Object.entries(charts)) {
  writeFileSync(
    resolve(folder, `${key}.png`),
    Buffer.from(chart.split(",")[1], "base64"),
  );
}
const styles = (style) =>
  Object.entries(style)
    .map(([k, v]) => {
      const name =
        {
          paddingVertical: "padding-block",
          paddingHorizontal: "padding-inline",
        }[k] ?? k.replace(/[A-Z]/g, (m) => "-" + m.toLowerCase());
      return name + ":" + v + (typeof v === "number" ? "pt" : "");
    })
    .join(";");
function render(node) {
  const html = node.children
    .map((c) => (typeof c === "string" ? escape(c) : render(c)))
    .join("");
  const css = styles(node.properties.style || {});
  if (node.type === "text") return `<div style="${css}">${html}</div>`;
  if (node.type === "image")
    return `<img width="490" alt="" src="${keys[node.properties.src]}.png" style="${css}">`;
  if (node.type === "page") return `<section>${html}</section>`;
  return `<div style="${node.properties.style?.flexDirection ? "display:flex;" : ""}${css}">${html}</div>`;
}
writeFileSync(
  resolve(folder, `pressjet-rich-${count}.html`),
  `<!doctype html><html lang="en"><head><title>North Quay Operations Register</title><meta charset="utf-8"><style>
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font: 10pt Arial, sans-serif; color: #263d34; }
section { position: relative; height: 296mm; padding: 39pt; break-after: page; }
section:last-child { break-after: auto; }
img { display: block; }
</style></head><body>${layout.children.map(render).join("")}</body></html>`,
);
