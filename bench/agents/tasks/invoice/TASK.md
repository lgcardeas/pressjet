# Task: invoice

Create `out.pdf`, an A4 invoice, from the data in `invoice.json`.

Requirements:

1. The first page starts with the word "Invoice", the invoice number, the issue and due dates, and
   the seller and buyer blocks (name, address lines, tax id).
2. A table with one row per item and these columns, in this order: `#`, `SKU`, `Description`,
   `Qty`, `Unit price`, `Amount`. Numbers are right-aligned. Long descriptions wrap inside their
   column.
3. The table's header row is repeated at the top of the table on every page the table reaches.
4. No item row is split across two pages.
5. After the table, right-aligned: `Subtotal`, `Tax (21%)` and `Total due` with their amounts.
   These three lines are on the same page. The payment note follows.
6. Every page has a footer with the invoice number and `Page X of Y` (for example `Page 2 of 5`).
7. All text is real, selectable text. Nothing is cut off at a page edge and nothing overlaps.
8. Use every value exactly as it is written in the data.
