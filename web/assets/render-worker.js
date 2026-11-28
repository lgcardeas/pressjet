import { File, OpenFile, WASI } from "./runtime/wasi/index.js";
import { expandTemplate } from "./runtime/template.js";

import { invoiceBatchLayout } from "./invoice-batch.js";

const encoder = new TextEncoder();
const modulePromise = WebAssembly.compileStreaming(
  fetch(new URL("./runtime/pressjet.wasm", import.meta.url)),
);

self.onmessage = async ({ data: request }) => {
  try {
    const module = await modulePromise;
    const started = performance.now();
    const layout = request.invoiceBatch
      ? invoiceBatchLayout(
          request.invoiceBatch.pages,
          request.invoiceBatch.sample,
          request.invoiceBatch.logo,
          expandTemplate,
        )
      : expandTemplate(request.template, request.data);
    const bytes = encoder.encode(JSON.stringify({ version: 1, layout }));
    const limitMiB = request.invoiceBatch ? 4 : 2;
    if (bytes.length > limitMiB * 1024 * 1024) {
      throw Error(
        `This render accepts up to ${limitMiB} MiB of expanded JSON.`,
      );
    }
    const output = new File([]);
    const errors = new File([]);
    const wasi = new WASI(
      [],
      [],
      [
        new OpenFile(new File(bytes)),
        new OpenFile(output),
        new OpenFile(errors),
      ],
    );
    const instance = await WebAssembly.instantiate(module, {
      wasi_snapshot_preview1: wasi.wasiImport,
    });
    const exit = wasi.start(instance);
    if (exit !== 0)
      throw Error(
        new TextDecoder().decode(errors.data).trim() ||
          "The renderer rejected this document.",
      );
    const elapsed = performance.now() - started;
    const pdf = output.data.slice();
    self.postMessage({ pdf, elapsed }, [pdf.buffer]);
  } catch (error) {
    self.postMessage({ error: String(error.message || error) });
  }
};
