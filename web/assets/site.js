async function readAsset(name, type = "json") {
  const response = await fetch(new URL(name, import.meta.url));
  if (!response.ok) throw new Error("Could not load " + name);
  return response[type]();
}
const [examples, metrics, invoice, footprint, csv] = await Promise.all([
  readAsset("examples.json"),
  readAsset("metrics.json"),
  readAsset("invoices.json"),
  readAsset("image-sizes.json"),
  readAsset("native-html-rows-summary.csv", "text"),
]);
const [header, ...records] = csv.trim().split(/\r?\n/);
const columns = header.split(",");
const serviceRows = records.map((line) =>
  Object.fromEntries(
    line
      .split(",")
      .map((v, i) => [columns[i], columns[i] === "engine" ? v : Number(v)]),
  ),
);
function downloadFile(url, filename) {
  const a = document.createElement("a");
  a.download = filename;
  a.href = url;
  document.body.append(a);
  a.click();
  a.remove();
}
const $ = (s) => document.querySelector(s);
let active,
  busy = false;
const make = (tag, text) => {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  return e;
};
function save(blob, name) {
  const u = URL.createObjectURL(blob),
    a = make("a");
  a.href = u;
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(u), 10000);
}
const saveJSON = (v, n) =>
  save(new Blob([JSON.stringify(v, null, 2)], { type: "application/json" }), n);
function previewDoc(el, d) {
  el.replaceChildren();
  el.append(
    make("small", "PRESSJET   /   DOCUMENT STUDIO"),
    make("h3", d.title),
    make("p", d.intro),
  );
  d.sections.forEach((s) => {
    const row = make("div");
    row.append(make("h4", s.label), make("p", s.example));
    el.append(row);
  });
}
function selectSample(i) {
  if (busy) return;
  active = examples[i];
  $("#brief").value = active.prompt;
  $("#live-data").value = JSON.stringify(active.data, null, 2);
  $("#sheet").className = "sheet";
  const im = make("img");
  im.src = active.image;
  im.alt = active.name + " rendered by the native Pressjet engine";
  $("#sheet").replaceChildren(im);
  $("#previewLabel").textContent = "Native PDF / A4";
  $("#pdf").textContent = "Download sample PDF ↓";
  $("#code").textContent = JSON.stringify(active.template, null, 2);
  $("#status").textContent =
    "Sample loaded. Try a brief such as “Make an agenda”. Local AI may download a model. Offline mode matches three sample layouts.";
  [...$("#samples").children].forEach((b, j) =>
    b.setAttribute("aria-pressed", String(i === j)),
  );
}
examples.forEach((s, i) => {
  const b = make("button", s.name);
  b.className = "pill";
  b.type = "button";
  b.onclick = () => selectSample(i);
  $("#samples").append(b);
});
selectSample(0);
$("#pdf").onclick = () => {
  if (active.pdf) {
    downloadFile(active.pdf, active.name + ".pdf");
  } else $("#render-live").click();
};
$("#template").onclick = () => saveJSON(active.template, "template.json");
$("#data").onclick = () => saveJSON(active.data, "data.json");
$("#icon").onclick = async () => {
  const u = document.querySelector(".brand img").src;
  const a = make("a");
  a.download = "pressjet-icon.svg";
  a.href = u;
  document.body.append(a);
  a.click();
  a.remove();
};
const schema = {
  type: "object",
  properties: {
    title: { type: "string" },
    intro: { type: "string" },
    sections: {
      type: "array",
      items: {
        type: "object",
        properties: { label: { type: "string" }, example: { type: "string" } },
        required: ["label", "example"],
        additionalProperties: false,
      },
    },
  },
  required: ["title", "intro", "sections"],
  additionalProperties: false,
};
const validText = (s, n) =>
  typeof s === "string" && s.trim().length > 0 && s.length <= n;
function compile(d) {
  if (
    !validText(d.title, 64) ||
    !validText(d.intro, 160) ||
    !Array.isArray(d.sections) ||
    !d.sections.length ||
    d.sections.length > 5 ||
    !d.sections.every(
      (s) => s && validText(s.label, 48) && validText(s.example, 140),
    )
  )
    throw Error("shape");
  const data = { intro: d.intro },
    text = (s, style) => ["text", { style }, s];
  const page = [
    "page",
    {
      size: "A4",
      style: { padding: 46, fontFamily: "Helvetica", color: "#182b27" },
    },
    text("PRESSJET   /   DOCUMENT STUDIO", {
      fontSize: 10,
      color: "#a32d12",
      marginBottom: 24,
    }),
    text(d.title, { fontSize: 30, fontWeight: "bold", marginBottom: 12 }),
    text(["field", "intro"], { fontSize: 13, marginBottom: 14 }),
  ];
  d.sections.forEach((s, i) => {
    const k = "section" + (i + 1);
    data[k] = s.example;
    page.push([
      "view",
      {
        style: {
          borderTopWidth: 1,
          borderTopColor: "#a9b0a6",
          paddingTop: 8,
          marginBottom: 12,
        },
      },
      text(s.label, { fontSize: 14, fontWeight: "bold" }),
      text(["field", k], { fontSize: 12, marginTop: 4 }),
    ]);
  });
  return {
    template: { v: 1, root: ["document", { title: d.title }, page] },
    data,
  };
}
const opts = {
  expectedInputs: [{ type: "text", languages: ["en"] }],
  expectedOutputs: [{ type: "text", languages: ["en"] }],
};
function offlineBrief(brief) {
  const kinds = [
    /dispatch|shipment|delivery|packing|albar[aá]n|env[ií]o/i,
    /project|brief|proyecto/i,
    /meeting|agenda|reuni[oó]n/i,
  ];
  const found = kinds
    .map((k, i) => (k.test(brief) ? i : -1))
    .filter((i) => i >= 0);
  if (found.length !== 1) {
    $("#status").textContent =
      "Offline sample matcher: try a dispatch slip, a project brief or a meeting agenda. New layouts require a supported local model.";
    return;
  }
  busy = false;
  selectSample(found[0]);
  $("#brief").value = brief;
  $("#status").textContent =
    "Offline sample match · " +
    active.name +
    ". This is a prepared template. Download its native PDF or reuse its JSON.";
}
$("#form").onsubmit = async (e) => {
  e.preventDefault();
  if (busy) return;
  const status = $("#status"),
    brief = $("#brief").value.trim();
  if (!brief) return;
  const lm = globalThis.LanguageModel;
  if (!lm) {
    offlineBrief(brief);
    return;
  }
  busy = true;
  $("#generate").disabled = true;
  $("#brief").disabled = true;
  [...$("#samples").children].forEach((b) => (b.disabled = true));
  let session;
  try {
    const v = await lm.availability(opts);
    if (v === "unavailable") {
      offlineBrief(brief);
      return;
    }
    status.textContent =
      v === "available"
        ? "Drafting a template on this device…"
        : "Preparing the browser model. The first download can take a few minutes…";
    session = await lm.create({
      ...opts,
      monitor(m) {
        m.addEventListener("downloadprogress", (e) => {
          if (e.total)
            status.textContent =
              "Downloading the local model · " +
              Math.round((100 * e.loaded) / e.total) +
              "%";
        });
      },
    });
    status.textContent = "Drafting a template on this device…";
    const reply = await session.prompt(
      "Design a reusable English document for this brief. Give a title of at most 60 characters, an intro of at most 150 characters, and 2 to 4 sections. Each section has a concise label and short fictional sample text under 120 characters. Brief: " +
        brief,
      { responseConstraint: schema },
    );
    const d = JSON.parse(reply),
      modelDoc = compile(d);
    active = modelDoc;
    $("#live-data").value = JSON.stringify(active.data, null, 2);
    $("#sheet").className = "sheet custom";
    previewDoc($("#sheet"), d);
    previewDoc($("#printout"), d);
    $("#previewLabel").textContent = "Browser layout preview / A4";
    $("#pdf").textContent = "Render draft PDF ↓";
    $("#code").textContent = JSON.stringify(active.template, null, 2);
    [...$("#samples").children].forEach((b) =>
      b.setAttribute("aria-pressed", "false"),
    );
    status.textContent =
      "Drafted on this device. Export the PDF with the Pressjet engine or download the template and data.";
  } catch (err) {
    status.textContent =
      "The local model could not complete this brief. Try a shorter request or choose a sample.";
  } finally {
    session?.destroy();
    busy = false;
    $("#generate").disabled = false;
    $("#brief").disabled = false;
    [...$("#samples").children].forEach((b) => (b.disabled = false));
  }
};
const agents = {
  Codex: [
    2440.75,
    1287.92,
    "47.2%",
    "Mean total input fell 26.0%. Fresh input rose 3.7%. All 24 PDFs passed.",
  ],
  "Claude Code": [
    2340.5,
    2202.5,
    "5.9%",
    "Mean total input rose 27.8% and estimated cost rose 17.5%. One Pressjet heading wrapped and missed a layout check.",
  ],
};
function agentChart() {
  const [a, b, s, n] = agents[$("#agent").value];
  $("#saving").textContent = s;
  $("#agentNote").textContent = n;
  const bars = $("#bars");
  bars.replaceChildren();
  [a, b].forEach((v, i) => {
    const label = make("div");
    label.className = "barlabel";
    label.append(
      make("span", i ? "Pressjet" : "Default"),
      make(
        "b",
        v.toLocaleString("en-US", { maximumFractionDigits: 1 }) + " tokens",
      ),
    );
    const bar = make("div");
    bar.className = "bar" + (i ? " ac" : "");
    const fill = make("i");
    fill.style.width = (v / Math.max(a, b)) * 100 + "%";
    bar.append(fill);
    bars.append(label, bar);
  });
}
$("#agent").onchange = agentChart;
agentChart();
function perf() {
  const idx = Number($("#pages").value),
    r = metrics[idx],
    k = $("#metric").value,
    unit = k === "ms" ? "ms" : "MiB";
  $("#reading").textContent = r[k].toFixed(1) + " " + unit;
  $("#renderLabel").textContent =
    (k === "ms" ? "Median wall time" : "Median peak RSS") +
    " · " +
    r.pages +
    (r.pages === 1 ? " physical page" : " physical pages");
  $("#pages").setAttribute("aria-valuetext", r.pages + " pages");
  const p = metrics.map((d, j) => [
    9 + j * 83,
    70 - (55 * d[k]) / Math.max(...metrics.map((m) => m[k])),
  ]);
  const svg = $("#trace");
  svg.replaceChildren();
  function add(tag, attrs) {
    const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [key, value] of Object.entries(attrs))
      n.setAttribute(key, value);
    svg.append(n);
    return n;
  }
  for (const y of [15, 42, 70])
    add("line", { x1: 8, x2: 343, y1: y, y2: y, stroke: "#ccd3c5" });
  add("polyline", {
    points: p.map((pt) => pt.join(",")).join(" "),
    fill: "none",
    stroke: "#455f50",
    "stroke-width": 2,
  });
  p.forEach(([x, y], j) => {
    const n = add("circle", {
      cx: x,
      cy: y,
      r: j === idx ? 5.8 : 3.5,
      fill: j === idx ? "#b73919" : "#526957",
    });
    n.style.cursor = "pointer";
    n.onclick = () => {
      $("#pages").value = j;
      perf();
    };
    const t = document.createElementNS(n.namespaceURI, "title");
    t.textContent = metrics[j].pages + " pages, " + metrics[j][k] + " " + unit;
    n.append(t);
  });
  svg.setAttribute(
    "aria-label",
    "Median " +
      (k === "ms" ? "elapsed time" : "peak memory") +
      " at 1, 10, 50, 100 and 200 pages: " +
      metrics.map((m) => m[k] + " " + unit).join(", "),
  );
}
$("#pages").oninput = perf;
$("#metric").onchange = perf;
perf();
$("#raw").onclick = () =>
  saveJSON(
    {
      date: "2026-11-28",
      host: "Linux x64, Intel Core i7-1265U",
      renderer: "pressjet 0.1.0",
      workload:
        "One A4 dispatch label per page, one warm-up and five fresh CLI processes per size",
      columns: ["elapsed_ms", "peak_rss_kib"],
      measurements: metrics,
    },
    "pressjet-native-observations.json",
  );
const engineNames = {
  pressjet: "Pressjet JSON",
  "pressjet-html": "Pressjet HTML",
  gotenberg: "Gotenberg",
  browserless: "Browserless",
  weasyprint: "WeasyPrint",
  "react-pdf": "react-pdf",
};
const measures = {
  median_latency_ms: ["Median HTTP time", "ms", "time"],
  p95_latency_ms: ["p95 HTTP time", "ms", "time"],
  median_cpu_ms: ["CPU time per request", "ms", "CPU time"],
  median_peak_sampled_mib: ["Median sampled peak RAM", "MiB", "peak RAM"],
  median_pdf_kib: ["Median output file size", "KiB", "PDF size"],
};
const pretty = (n, places = 2) =>
  Number(n).toLocaleString("en-US", { maximumFractionDigits: places });
function barRow(label, value, maximum, formatted, classes) {
  const row = make("div");
  row.className = "raceRow " + classes;
  const track = make("span"),
    fill = make("i");
  track.className = "track";
  fill.style.width = (value / maximum) * 100 + "%";
  track.append(fill);
  row.append(make("span", label), track, make("b", formatted));
  return row;
}
const peers = ["gotenberg", "browserless", "react-pdf", "weasyprint"];
function comparisonNote(value, other) {
  const percent = (100 * (value - other)) / other;
  const rounded = pretty(Math.abs(percent), 1);
  if (Math.abs(percent) < 0.05) return "Even (to 0.1%)";
  return rounded + "% " + (percent < 0 ? "lower" : "higher");
}
function compareRow(id, value, maximum, unit, focus, baseline, places) {
  const row = barRow(
    engineNames[id],
    value,
    maximum,
    pretty(value, places) + " " + unit,
    id === focus ? "pj hot" : "",
  );
  const note = make(
    "span",
    id === focus ? "Reference" : comparisonNote(baseline, value),
  );
  note.className =
    "versus" + (id === focus ? " neutral" : baseline > value ? " higher" : "");
  row.append(note);
  row.dataset.engine = id;
  if (new URLSearchParams(location.search).get("peer") === id)
    row.classList.add("selected");
  return row;
}
function serviceChart() {
  const k = $("#measure").value,
    id = $("#focus").value,
    size = Number($("#workload").value);
  const rows = serviceRows
    .filter(
      (r) => r.rows === size && (r.engine === id || peers.includes(r.engine)),
    )
    .sort((a, b) => a[k] - b[k]);
  const a = rows.find((r) => r.engine === id)[k],
    unit = measures[k][1],
    pages = { 1: 1, 100: 4, 500: 17 }[size];
  $("#focusName").textContent = engineNames[id];
  $("#readingService").textContent = pretty(a) + " " + unit;
  $("#metricName").textContent = measures[k][0];
  $("#contextService").textContent =
    size +
    " invoice " +
    (size === 1 ? "item" : "items") +
    " · " +
    pages +
    " printed " +
    (pages === 1 ? "page" : "pages");
  $("#formatNote").textContent =
    "Gotenberg, Browserless and WeasyPrint render HTML. The react-pdf adapter builds React components. " +
    (id === "pressjet"
      ? "Pressjet renders the equivalent native JSON tree."
      : "Pressjet renders HTML with its isolated worker.");
  $("#chartTitle").textContent = measures[k][0];
  $("#vsLegend").textContent =
    "Percentages show how much lower or higher " +
    engineNames[id] +
    " measured relative to each competitor.";
  $("#rank").replaceChildren(
    ...rows.map((r) =>
      compareRow(r.engine, r[k], rows.at(-1)[k], unit, id, a, 2),
    ),
  );
}
const params = new URLSearchParams(location.search);
const selectors = { input: "focus", items: "workload", metric: "measure" };
for (const [key, id] of Object.entries(selectors)) {
  const control = document.getElementById(id),
    value = params.get(key);
  if ([...control.options].some((option) => option.value === value))
    control.value = value;
  control.addEventListener("change", () => {
    params.set(key, control.value);
    history.replaceState(null, "", "?" + params.toString() + "#benchmarks");
    serviceChart();
  });
}
serviceChart();
$("#share").addEventListener("click", async () => {
  const link = new URL(location.href);
  link.hash = "benchmarks";
  for (const [key, id] of Object.entries(selectors))
    link.searchParams.set(key, document.getElementById(id).value);
  try {
    await navigator.clipboard.writeText(link.href);
    $("#share").textContent = "Link copied ✓";
  } catch {
    location.href = link.href;
    $("#share").textContent = "Copy the address in your browser";
  }
});
function imageChart() {
  const k = $("#sizeMode").value,
    id = $("#imageInput").value;
  const entries = [id, ...peers]
    .map((engine) => [
      engine,
      (engine === "pressjet-html"
        ? footprint.pressjet[k] + footprint.worker[k]
        : footprint[engine][k]) / 1048576,
    ])
    .sort((a, b) => a[1] - b[1]);
  const a = entries.find((r) => r[0] === id)[1];
  $("#imageCompareKey").textContent =
    engineNames[id] + " image size relative to each competitor";
  $("#imagechart").replaceChildren(
    ...entries.map(([engine, v]) =>
      compareRow(engine, v, entries.at(-1)[1], "MiB", id, a, 1),
    ),
  );
}
$("#sizeMode").onchange = imageChart;
$("#imageInput").onchange = imageChart;
imageChart();
$("#imagesRaw").onclick = () =>
  saveJSON(
    {
      date: "2026-11-28",
      platform: "linux/amd64",
      units: "bytes",
      method:
        "Docker Engine GET /images/{name}/json?manifests=1. Select the available linux/amd64 image manifest. Content = Size.Content. Unpacked = ImageData.Size.Unpacked. HTML pair sums API and worker.",
      images: footprint,
    },
    "container-image-sizes.json",
  );

let format = "json";
function showFormat(f) {
  format = f;
  const a = invoice[f],
    html = f === "html";
  $("#jsonTab").setAttribute("aria-pressed", String(!html));
  $("#htmlTab").setAttribute("aria-pressed", String(html));
  $("#endpoint").textContent = "POST " + a.path;
  $("#fmtDesc").textContent = html
    ? "Populated markup and print CSS for the isolated HTML worker."
    : "A document contains pages. Each page holds the text, images and views to lay out.";
  $("#sourcecode").textContent = html
    ? a.body.html
    : JSON.stringify(a.body, null, 2);
  $("#sourcecode").scrollTop = 0;
  $("#proof").src = a.image;
  $("#proof").alt =
    "Invoice 1042 rendered from " + (html ? "HTML" : "native JSON");
  $("#bytecount").textContent = pretty(a.bytes / 1024, 1) + " KiB · PDF";
}
$("#jsonTab").onclick = () => showFormat("json");
$("#htmlTab").onclick = () => showFormat("html");
showFormat("json");
$("#examplePDF").onclick = () =>
  downloadFile(invoice[format].pdf, "invoice-1042-" + format + ".pdf");
$("#signed").onclick = () =>
  downloadFile(invoice.signed, "invoice-1042-test-signed.pdf");
$("#getrequest").onclick = () =>
  saveJSON(invoice[format].body, "invoice-1042-" + format + "-request.json");
document.querySelectorAll(".copy").forEach(
  (btn) =>
    (btn.onclick = async () => {
      const text = document.getElementById(btn.dataset.copy).textContent;
      try {
        await navigator.clipboard.writeText(text);
        btn.textContent = "Copied ✓";
      } catch {
        const r = document.createRange();
        r.selectNodeContents(document.getElementById(btn.dataset.copy));
        const s = getSelection();
        s.removeAllRanges();
        s.addRange(r);
        btn.textContent = "Selected · copy with keyboard";
      }
      setTimeout(
        () =>
          (btn.textContent =
            btn.dataset.copy === "startup" ? "Copy commands" : "Copy source"),
        2200,
      );
    }),
);

function renderOnDevice(template, data) {
  return new Promise((resolve, reject) => {
    const worker = new Worker(new URL("./render-worker.js", import.meta.url), {
      type: "module",
    });
    const finish = () => {
      clearTimeout(timer);
      worker.terminate();
    };
    const timer = setTimeout(() => {
      finish();
      reject(Error("The local render timed out. Try fewer records."));
    }, 60000);
    worker.onerror = () => {
      finish();
      reject(
        Error("Could not start the browser renderer. Reload and try again."),
      );
    };
    worker.onmessage = ({ data: result }) => {
      finish();
      if (result.error) reject(Error(result.error));
      else resolve(result);
    };
    worker.postMessage({ template, data });
  });
}
async function exportOnDevice(button, status, values, filename) {
  button.disabled = true;
  status.textContent = "Loading the local engine and rendering…";
  try {
    const { template, data } = values();
    const { pdf, elapsed } = await renderOnDevice(template, data);
    save(new Blob([pdf], { type: "application/pdf" }), filename);
    status.textContent =
      "Rendered on your device in " +
      elapsed.toFixed(1) +
      " ms · " +
      (pdf.byteLength / 1024).toFixed(1) +
      " KiB. Time excludes engine download and compilation.";
  } catch (error) {
    status.textContent = error.message;
  } finally {
    button.disabled = false;
  }
}
$("#render-live").onclick = () =>
  exportOnDevice(
    $("#render-live"),
    $("#status"),
    () => ({
      template: active.template,
      data: JSON.parse($("#live-data").value),
    }),
    "pressjet-export.pdf",
  );
$("#run-size").onclick = () =>
  exportOnDevice(
    $("#run-size"),
    $("#run-result"),
    () => {
      const count = metrics[Number($("#pages").value)].pages;
      return {
        template: {
          v: 1,
          root: [
            "document",
            [
              "each",
              "pages",
              [
                "page",
                { size: "A4", style: { padding: 32 } },
                ["text", { style: { fontSize: 14 } }, ["field", "label"]],
              ],
            ],
          ],
        },
        data: {
          pages: Array.from({ length: count }, (_, i) => ({
            label: "Dispatch slip " + String(i + 1).padStart(3, "0"),
          })),
        },
      };
    },
    "dispatch-slips.pdf",
  );
