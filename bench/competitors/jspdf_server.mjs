// Benchmark-only HTTP adapter for jsPDF: POST /render with the invoice data as JSON, answers
// the PDF. jsPDF draws at coordinates, so the table, its pagination (rows kept whole) and the
// page footers come from jspdf-autotable, jsPDF's standard table plugin.
import http from "node:http";
import { jsPDF } from "jspdf";
import { autoTable } from "jspdf-autotable";

const MARGIN = { top: 32, right: 32, bottom: 48, left: 32 };

function invoice({ title, rows, total }) {
  const doc = new jsPDF({ unit: "pt", format: "letter" });
  const width = doc.internal.pageSize.getWidth();
  const height = doc.internal.pageSize.getHeight();

  doc.setProperties({ title });
  doc.setFillColor(36, 36, 36);
  doc.rect(MARGIN.left, MARGIN.top, width - MARGIN.left - MARGIN.right, 52, "F");
  doc.setTextColor(255, 255, 255);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(11);
  doc.text(["Example Freight Co.", "100 Example Road, Springfield"], MARGIN.left + 12, MARGIN.top + 22);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(16);
  // Right-aligned text with letter spacing is placed by hand: jsPDF's align ignores the spacing.
  const word = "INVOICE";
  const spaced = doc.getTextWidth(word) + 2 * (word.length - 1);
  doc.setCharSpace(2);
  doc.text(word, width - MARGIN.right - 12 - spaced, MARGIN.top + 32);
  doc.setCharSpace(0);

  autoTable(doc, {
    startY: MARGIN.top + 64,
    margin: MARGIN,
    head: [
      [
        "DESCRIPTION",
        { content: "QTY", styles: { halign: "center" } },
        { content: "AMOUNT", styles: { halign: "right" } },
      ],
    ],
    body: rows,
    showHead: "firstPage",
    rowPageBreak: "avoid",
    theme: "plain",
    styles: {
      font: "helvetica",
      fontSize: 9,
      textColor: 17,
      cellPadding: { top: 6, bottom: 6, left: 0, right: 0 },
      lineColor: [229, 231, 235],
      lineWidth: { bottom: 0.5 },
    },
    headStyles: { fontSize: 7, fontStyle: "normal", lineWidth: 0 },
    columnStyles: {
      0: { cellPadding: { top: 6, bottom: 6, left: 0, right: 24 } },
      1: { cellWidth: 40, halign: "center" },
      2: { cellWidth: 80, halign: "right", font: "courier" },
    },
  });

  let y = doc.lastAutoTable.finalY + 24;
  if (y > height - MARGIN.bottom) {
    doc.addPage();
    y = MARGIN.top + 12;
  }
  doc.setFont("helvetica", "bold");
  doc.setFontSize(12);
  doc.setTextColor(17, 17, 17);
  doc.text(`Amount due (USD) ${total}`, width - MARGIN.right, y, { align: "right" });

  const pages = doc.getNumberOfPages();
  doc.setFont("helvetica", "normal");
  doc.setFontSize(7);
  doc.setTextColor(107, 114, 128);
  for (let page = 1; page <= pages; page += 1) {
    doc.setPage(page);
    doc.text(`Page ${page} of ${pages}`, MARGIN.left, height - 20);
  }

  return Buffer.from(doc.output("arraybuffer"));
}

http
  .createServer(async (request, response) => {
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
      const pdf = invoice(JSON.parse(Buffer.concat(parts).toString()));
      response.writeHead(200, { "Content-Type": "application/pdf", "Content-Length": pdf.length }).end(pdf);
    } catch {
      response.writeHead(400).end("render failed");
    }
  })
  .listen(8080);
