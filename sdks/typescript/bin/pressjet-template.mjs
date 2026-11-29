#!/usr/bin/env node
import { readFile, writeFile } from "node:fs/promises";
import { checkLocal, renderLocal } from "pressjet/local";
import { expandTemplate } from "pressjet/template";

const help = `pressjet-template check  TEMPLATE DATA
pressjet-template render TEMPLATE DATA OUTPUT.pdf

TEMPLATE is a JSON file or a built-in name: dispatch-slips (one A4 page per label)
or dispatch-list (labels in a flowing list). Both read {"pages":[{"label":"..."}]}.
section-report reads {title,sections:[{heading,paragraphs:[{body}]}]}.
DATA is an application-owned JSON file. Use its field names in the model prompt.
Return only {"v":1,"root":["document", ...]}. Nodes are [kind, optional native
properties, ...children]; kinds: document, page, view, text, image, barcode.
["each","rows",child] repeats a child for records; ["field","key"] inserts the
current record's string or number inside text. Strings inside text are literal.
An image may use {"src":["field","logo"]} for application-supplied embedded PNG/JPEG,
and a barcode {"value":["field","code"]} for the current record's string or number.
Example: {"v":1,"root":["document",["page",["each","rows",["text",["field","name"]]]]]}`;

async function readJson(path) {
  const text = await readFile(path, "utf8");
  try {
    return JSON.parse(text);
  } catch {
    throw new Error(`Invalid JSON in ${path}`);
  }
}

async function main(args) {
  if (args.length === 1 && ["-h", "--help"].includes(args[0])) {
    console.log(help);
    return 0;
  }
  const [command, templateName, dataPath, output] = args;
  if (!((command === "check" && args.length === 3) || (command === "render" && args.length === 4))) {
    console.error(help);
    return 2;
  }
  const templatePath = ["dispatch-slips", "dispatch-list", "section-report"].includes(templateName)
    ? new URL(`../templates/${templateName}.json`, import.meta.url)
    : templateName;
  const [template, data] = await Promise.all([readJson(templatePath), readJson(dataPath)]);
  const document = expandTemplate(template, data);
  if (command === "render") {
    const bytes = await renderLocal(document);
    await writeFile(output, bytes);
    console.log(`Wrote ${output} (${bytes.length} bytes)`);
    return 0;
  }
  const { ok, pageCount, diagnostics, dropped } = await checkLocal(document);
  const first = [
    ...diagnostics.filter((d) => d.severity === "error"),
    ...diagnostics.filter((d) => d.severity === "warning"),
  ].slice(0, 3);
  console.log(
    JSON.stringify({
      ok,
      pageCount,
      diagnostics: first,
      omitted: diagnostics.length + dropped - first.length,
    }),
  );
  return ok ? 0 : 1;
}

try {
  process.exitCode = await main(process.argv.slice(2));
} catch (error) {
  // A failed render can contain a native report. Keep a tool reply small even for repeated defects.
  const message = error instanceof Error ? error.message : String(error);
  console.error(message.length <= 2000 ? message : message.slice(0, 1997) + "...");
  process.exitCode = 1;
}
