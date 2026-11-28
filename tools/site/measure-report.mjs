import { execFileSync, spawnSync } from "node:child_process";
import {
  copyFileSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { arch, cpus, platform, tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { performance } from "node:perf_hooks";
import { reportLayout } from "../../web/assets/report-workload.js";

const [binaryPath, outputPath] = process.argv.slice(2);
if (!binaryPath || !outputPath) {
  throw new Error(
    "Usage: node tools/site/measure-report.mjs <pressjet> <output-directory>",
  );
}
const binary = resolve(binaryPath);
const output = resolve(outputPath);
mkdirSync(output, { recursive: true });
const charts = JSON.parse(
  readFileSync(
    new URL("../../web/assets/report-charts.json", import.meta.url),
    "utf8",
  ),
);
const temp = mkdtempSync(join(tmpdir(), "pressjet-report-"));
const input = join(temp, "layout.json");
const pdf = join(temp, "report.pdf");
const rss = join(temp, "rss.txt");
const trials = 9;
const sizes = [1, 10, 50, 100, 200];
const median = (values) =>
  [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)];
const run = () => {
  const start = performance.now();
  const result = spawnSync(
    "/usr/bin/time",
    ["-f", "%M", "-o", rss, binary, "render", input, "-o", pdf],
    {
      encoding: "utf8",
      stdio: ["ignore", "pipe", "pipe"],
    },
  );
  const elapsed = performance.now() - start;
  if (result.error) throw result.error;
  if (result.status !== 0 || !result.stderr.includes("no layout problems")) {
    throw new Error(result.stderr);
  }
  return [Number(elapsed.toFixed(4)), Number(readFileSync(rss, "utf8"))];
};

try {
  const measurements = sizes.map((pages) => {
    writeFileSync(input, JSON.stringify(reportLayout(pages, charts)));
    run();
    const runs = Array.from({ length: trials }, run);
    if (pages >= 100)
      copyFileSync(pdf, join(output, `operations-register-${pages}.pdf`));
    const result = {
      pages,
      runs,
      ms: Number(median(runs.map(([ms]) => ms)).toFixed(1)),
      mib: Number((median(runs.map(([, peak]) => peak)) / 1024).toFixed(1)),
    };
    console.log(pages, result.ms, "ms", result.mib, "MiB");
    return result;
  });
  writeFileSync(
    join(output, "operations-register-metrics.json"),
    JSON.stringify(
      {
        date: new Date().toISOString().slice(0, 10),
        host: `${platform()} ${arch()}, ${cpus()[0].model.trim()}`,
        renderer: execFileSync(binary, ["--version"], {
          encoding: "utf8",
        }).trim(),
        workload:
          "North Quay Operations Register, A4. Per page: prose, KPI summary, table (8–10 records), embedded PNG chart and page number.",
        trials,
        warmups: 1,
        columns: ["elapsed_ms", "peak_rss_kib"],
        measurements,
      },
      null,
      2,
    ) + "\n",
  );
} finally {
  rmSync(temp, { recursive: true, force: true });
}
