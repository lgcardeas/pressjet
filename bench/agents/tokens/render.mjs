// Internal driver for measure.py. Node measures the public SDK and writes tokenizable texts.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { performance } from "node:perf_hooks";
import { renderLocal } from "../../../sdks/typescript/dist/esm/local.js";
import { expandTemplate } from "../../../sdks/typescript/dist/esm/template.js";
import { compact, workload } from "./workloads.mjs";

const [out, trialsText, pagesText] = process.argv.slice(2);
const trials = Number(trialsText);
const counts = pagesText.split(",").map(Number);
// Six permutations ensure each of the three arms runs in every position equally often.
const order = [
  ["native", "inline", "bound"],
  ["inline", "bound", "native"],
  ["bound", "native", "inline"],
  ["bound", "inline", "native"],
  ["native", "bound", "inline"],
  ["inline", "native", "bound"],
];

function extract(bytes) {
  const text = execFileSync("pdftotext", ["-enc", "UTF-8", "-layout", "-", "-"], {
    input: bytes,
    encoding: "utf8",
    maxBuffer: 128 * 1024 * 1024,
  });
  const pages = text.split("\f");
  assert.equal(pages.pop().trim(), "");
  return pages.map((s) => s.replace(/\s+/gu, " ").trim());
}

function expectedText(data) {
  return data.pages.map((page) => {
    const cells = page.rows
      ? page.rows.flatMap((row) => [row.id, row.label, row.cost])
      : page.paragraphs.map((p) => p.body);
    return [page.title, ...cells].join(" ");
  });
}

for (const name of ["ledger", "prose"]) {
  for (const pages of counts) {
    const fixture = workload(name, pages);
    const { data, expected, bound, inline, protocols } = fixture;
    const prompts = [];
    for (const [arm, prompt, reply] of protocols) {
      const calls = Array.isArray(prompt) ? prompt : [[prompt, reply]];
      if (arm === "content-only-batched") {
        const combined = { pages: calls.flatMap(([, response]) => JSON.parse(response).pages) };
        assert.deepEqual(expandTemplate(bound, combined), expected);
      }
      prompts.push({ arm, calls });
    }
    writeFileSync(join(out, `${name}-${pages}-messages.json`), JSON.stringify(prompts));
    const nativeJSON = JSON.stringify(expected),
      inlineJSON = JSON.stringify(inline),
      boundJSON = JSON.stringify(bound),
      dataJSON = JSON.stringify(data);
    const produce = {
      native: () => JSON.parse(nativeJSON),
      inline: () => expandTemplate(JSON.parse(inlineJSON), {}),
      bound: () => expandTemplate(JSON.parse(boundJSON), name === "prose" ? JSON.parse(dataJSON) : data),
    };
    for (const make of Object.values(produce)) assert.deepEqual(make(), expected);
    const gold = await renderLocal(expected);
    const actual = extract(gold);
    assert.equal(actual.length, pages);
    assert.deepEqual(actual, expectedText(data));
    const times = [];
    for (let trial = 0; trial < trials; trial++) {
      for (const mode of order[trial % order.length]) {
        const start = performance.now();
        const tree = produce[mode]();
        const ready = performance.now();
        const pdf = await renderLocal(tree);
        const stop = performance.now();
        assert.ok(gold.equals(pdf), name + " PDF mismatch in " + mode);
        times.push({
          trial: trial + 1,
          mode,
          prepare_ms: ready - start,
          render_ms: stop - ready,
          total_ms: stop - start,
        });
      }
    }
    const digest = createHash("sha256").update(gold).digest("hex");
    writeFileSync(
      join(out, `${name}-${pages}-render.json`),
      JSON.stringify({ pages: actual.length, pdf_bytes: gold.length, sha256: digest, times }),
    );
    console.error(`${name} ${pages} pages: identical native/compact/bound PDF, text and order verified`);
  }
}

// These four documents were authored during the earlier Codex benchmark. Measure a lossless
// re-encoding of each saved layout, independently of the synthetic scaling workloads.
const archive = new URL("../results/2026-11-28/runs/codex/pressjet/", import.meta.url);
const historical = [];
for (const task of ["contract", "datasheet", "invoice", "report"]) {
  const expected = JSON.parse(readFileSync(new URL(task + "/1/work/doc.json", archive), "utf8"));
  const packed = { v: 1, root: compact(expected) };
  const expanded = expandTemplate(packed, {});
  assert.deepEqual(expanded, expected);
  const native = await renderLocal(expected);
  assert.ok(native.equals(await renderLocal(expanded)), task + " compact PDF mismatch");
  historical.push({
    task,
    pages: extract(native).length,
    sha256: createHash("sha256").update(native).digest("hex"),
    native: JSON.stringify(expected),
    compact: JSON.stringify(packed),
  });
}
writeFileSync(join(out, "historical.json"), JSON.stringify(historical));
