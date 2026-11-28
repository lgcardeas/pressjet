// Exercise the exact WASI worker and runtime shipped to Pages in a module-worker harness.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

globalThis.self = globalThis;
globalThis.fetch = async (url) =>
  new Response(await readFile(url), {
    headers: { "Content-Type": "application/wasm" },
  });
await import("../../web/assets/render-worker.js");
const template = {
  v: 1,
  root: ["document", ["each", "pages", ["page", ["text", ["field", "label"]]]]],
};
for (const count of [1, 200]) {
  let response;
  globalThis.postMessage = (message) => {
    response = message;
  };
  await self.onmessage({
    data: {
      template,
      data: {
        pages: Array.from({ length: count }, (_, i) => ({
          label: "Box " + (i + 1),
        })),
      },
    },
  });
  assert.equal(response.error, undefined);
  const pdf = Buffer.from(response.pdf).toString("latin1");
  assert(pdf.startsWith("%PDF-"));
  assert.match(pdf, new RegExp("/Count\\s+" + count + "\\b"));
}
console.log("The browser engine rendered 1 and 200 pages.");
