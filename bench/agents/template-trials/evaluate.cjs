// Run generated JavaScript only inside the disposable container configured by verify.py.
const { readFileSync } = require("node:fs");
const { runInNewContext } = require("node:vm");
const { document, page, text } = require("/sdk/index.js");
const { arm, answer, data } = JSON.parse(readFileSync(0, "utf8"));
let doc;
if (arm === "template") {
  doc = require("/sdk/template.js").expandTemplate(JSON.parse(answer), data);
} else {
  doc = runInNewContext(`(${answer})(data)`, { document, page, text, data }, {
    timeout: 2000, contextCodeGeneration: { strings: false, wasm: false },
  });
}
process.stdout.write(JSON.stringify(doc));
