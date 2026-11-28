# Public invoice fidelity corpus

The originals below are public MIT-licensed templates. Their inputs, repository-owned images and license notices are pinned here so the test can run offline. The reference renderer is WeasyPrint 70.0. These are locally generated references, independent of the Pressjet importer.

| Upstream revision | Features exercised | Result with the original input |
| --- | --- | --- |
| [Sparksuite](https://github.com/sparksuite/simple-html-invoice-template/tree/7d74fe34c862b7712f1a23a3f12147a4a8bd53e1) | Nested layout tables, colspan, responsive rules, a logo, right-aligned prices and total | Rejected by the pilot. The reference has three items and a $385.00 total. |
| [Anvil](https://github.com/anvilco/html-pdf-invoice-template/tree/1d6c94d28994fe434b0098219ce284b17662490a) | HTML fragment plus two stylesheets, rowspan, quantity and price columns, running footer and page counters | Rejected by the pilot. The reference has three items and a $105.00 total. |

For Anvil, the reference uses the author's two published stylesheets and horizontal page margins. Its remotely hosted company logo is omitted; the repository includes the footer heart. For Sparksuite the reference renderer resolves the upstream logo URL to the bundled PNG. No network connection is needed at render time.

## First migration result

The hand-adapted [Anvil line-item excerpt](anvil/items-pilot.html) uses the original quantities, descriptions, unit prices, subtotals and total. It exercises the local importer's CSS class rules. Its scope is the items and total. Both full reference PDFs and the excerpt passed checks on row order, monetary amounts and one-page output.

The excerpt moves the right edge of the total 11.0 pt rightward and its top 318.0 pt upward relative to the full Anvil reference. It drops the surrounding invoice sections and column geometry. It passes the financial content check for the excerpt and fails as a visual substitute for the original. Both references use tables for alignment; implementing column layout and retaining the surrounding content has higher priority for these fixtures than adding more colors or font weights. The two fixtures do not estimate broader customer compatibility.

![Offline references for Sparksuite and Anvil alongside the adapted Pressjet excerpt](comparison.png)

## Reproduce the comparison

Use the benchmark image built in the [pilot setup](../README.md), the Pressjet release binary, Python 3 and Poppler on the host. Run from the repository root:

```sh
pilot="$PWD/experiments/html-invoices"
out=$(mktemp -d)
for family in sparksuite anvil; do
  docker run --rm --read-only --tmpfs /tmp --network none --cap-drop ALL --memory 256m \
    -v "$pilot:/pilot:ro" --entrypoint python pressjet-invoice-pilot \
    -B /pilot/references/render.py "$family" > "$out/$family.pdf" || exit 1
done
docker run --rm -i --read-only --network none --cap-drop ALL --memory 128m \
  -v "$pilot:/pilot:ro" --entrypoint python pressjet-invoice-pilot \
  -B /pilot/import_invoice.py < "$pilot/references/anvil/items-pilot.html" > "$out/items.json" &&
  target/static/release/pressjet render "$out/items.json" -o "$out/items.pdf"
python3 "$pilot/references/check.py" "$out"
```

Each measured anchor comes from Poppler's word bounding box in PDF points from the top-left of the page. Open the PDFs to inspect the other layout differences.
