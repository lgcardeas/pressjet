const usd = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
});

function cents(value, label) {
  if (!Number.isSafeInteger(value) || value < 0) {
    throw new Error(label + " must be a nonnegative integer.");
  }
  return value;
}

export function prepareInvoiceData(data) {
  if (data.currency !== "USD") throw new Error("This sample uses USD.");
  if (!Array.isArray(data.lines) || !data.lines.length) {
    throw new Error("Add at least one invoice line.");
  }

  const money = (value) => usd.format(value / 100);
  let subtotal = 0;
  const lines = data.lines.map((line, index) => {
    const quantity = cents(line.quantity, "Line " + (index + 1) + " quantity");
    const rate = cents(line.unitCents, "Unit price in cents");
    const amount = cents(quantity * rate, "Line amount in cents");
    subtotal = cents(subtotal + amount, "Subtotal in cents");
    return { ...line, rate: money(rate), amount: money(amount) };
  });
  const discount = cents(data.discountCents, "Discount in cents");
  const paid = cents(data.paidCents, "Deposit in cents");
  const taxBps = cents(data.taxBps, "Tax rate in basis points");
  if (discount > subtotal || taxBps > 10_000) {
    throw new Error(
      "Check the discount and enter a tax rate between 0 and 100%.",
    );
  }

  const tax = Math.round(
    cents((subtotal - discount) * taxBps, "Tax calculation") / 10_000,
  );
  const total = cents(subtotal - discount + tax, "Total in cents");
  if (paid > total) throw new Error("The deposit exceeds the invoice total.");

  return {
    ...data,
    lines,
    subtotal: money(subtotal),
    discount: money(discount),
    taxLabel: "Sales tax (" + taxBps / 100 + "%)",
    tax: money(tax),
    total: money(total),
    paid: money(paid),
    balance: money(total - paid),
  };
}
