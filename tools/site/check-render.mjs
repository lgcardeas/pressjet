// Exercise the same WASI worker and documents used by the site.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { prepareInvoiceData } from "../../web/assets/invoice-data.js";

const readAsset = async (name) =>
  JSON.parse(
    await readFile(new URL("../../web/assets/" + name, import.meta.url)),
  );

globalThis.self = globalThis;
globalThis.fetch = async (url) =>
  new Response(await readFile(url), {
    headers: { "Content-Type": "application/wasm" },
  });
await import("../../web/assets/render-worker.js");

async function render(input, count) {
  let response;
  globalThis.postMessage = (message) => {
    response = message;
  };
  await self.onmessage({ data: input });
  assert.equal(response.error, undefined);
  const pdf = Buffer.from(response.pdf).toString("latin1");
  assert(pdf.startsWith("%PDF-"));
  assert.match(pdf, new RegExp("/Count\\s+" + count + "\\b"));
  return pdf;
}

const examples = await readAsset("examples.json");
const invoice = examples.find((example) => example.kind === "invoice");
const logo = await readAsset("invoice-batch-mark.json");
for (const pages of [1, 200]) {
  const pdf = await render(
    { invoiceBatch: { pages, sample: invoice, logo } },
    pages,
  );
  assert.match(pdf, /\/Subtype\s*\/Image\b/);
}
invoice.input.lines[0].quantity += 1;
const data = prepareInvoiceData(invoice.input);
assert.equal(data.balance, "$2,638.69");
await render({ template: invoice.template, data }, 1);

console.log(
  "The browser engine rendered the edited invoice and the invoice batch at 1 and 200 pages.",
);
