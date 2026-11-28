import { prepareInvoiceData } from "./invoice-data.js";

const buyers = [
  [
    "Marin Workshop",
    "240 Channel Street, Suite 300",
    "San Francisco, CA 94158",
  ],
  ["Birchline Fixtures", "316 Mason Avenue", "Seattle, WA 98104"],
  ["Eastbank Exhibits", "92 Foundry Road, Unit 4", "Portland, OR 97214"],
  ["Cedar Field Studio", "508 Willow Street", "Spokane, WA 99201"],
  ["Vale Display Works", "71 Market Street, Suite 200", "Tacoma, WA 98402"],
  ["Bridgeway Retail Group", "316 Union Avenue", "Boise, ID 83702"],
];

const date = new Intl.DateTimeFormat("en-GB", {
  year: "numeric",
  month: "short",
  day: "numeric",
  timeZone: "UTC",
});

export function invoiceBatchData(sample, index) {
  const [customer, customerStreet, customerCity] =
    buyers[index % buyers.length];
  const day = 5 + Math.floor(index / 4);
  return prepareInvoiceData({
    ...sample.input,
    number: "INV-" + (1043 + index),
    purchaseOrder: "PO-" + (56019 + index),
    customer,
    customerStreet,
    customerCity,
    issueDate: date.format(Date.UTC(2026, 9, day)),
    dueDate: date.format(Date.UTC(2026, 9, day + 30)),
    lines: sample.input.lines.slice(0, 6 + (index % 3)).map((item, line) => ({
      ...item,
      quantity: 1 + ((index * 13 + line * 7) % item.quantity),
    })),
    discountCents: [0, 2_500, 5_000, 7_500][index % 4],
    paidCents: [0, 10_000, 20_000][index % 3],
  });
}

export function invoiceBatchLayout(pageCount, sample, logo, expandTemplate) {
  const pages = Array.from({ length: pageCount }, (_, index) => {
    const data = invoiceBatchData(sample, index);
    const [page] = expandTemplate(sample.template, data).children;
    // Reserve room beside the issuer block without changing the editable sample.
    const [heading] = page.children;
    const [, issuer] = heading.children;
    issuer.properties.style.paddingRight = 42;
    page.children.push({
      type: "image",
      properties: {
        src: logo,
        style: {
          position: "absolute",
          right: 38,
          top: 39,
          width: 32,
          height: 32,
        },
      },
      children: [],
    });
    return page;
  });

  return {
    type: "document",
    properties: {
      title: "North Quay Supply · Invoice batch",
      author: "North Quay Supply",
    },
    children: pages,
  };
}
