// Single-request-at-a-time measurements use only the four invoice primitives.
import http from "node:http";
import { createElement } from "react";
import { Document, Page, Text, View, renderToBuffer } from "@react-pdf/renderer";

const types = { document: Document, page: Page, text: Text, view: View };

function element(node) {
  if (typeof node === "string") return node;
  const { pageNumberText, ...props } = node.properties;
  if (pageNumberText) {
    props.render = ({ pageNumber, totalPages }) =>
      pageNumberText.replace("{pageNumber}", pageNumber).replace("{totalPages}", totalPages);
  }
  return createElement(types[node.type], props, ...node.children.map(element));
}

http.createServer(async (request, response) => {
  if (request.method !== "POST" || request.url !== "/render") {
    response.writeHead(404).end();
    return;
  }
  try {
    const parts = [];
    let size = 0;
    for await (const part of request) {
      size += part.length;
      if (size > 8 * 1024 * 1024) throw new Error("oversized fixture");
      parts.push(part);
    }
    const { layout } = JSON.parse(Buffer.concat(parts).toString());
    const pdf = await renderToBuffer(element(layout));
    response.writeHead(200, { "Content-Type": "application/pdf", "Content-Length": pdf.length }).end(pdf);
  } catch {
    response.writeHead(400).end("render failed");
  }
}).listen(8080);
