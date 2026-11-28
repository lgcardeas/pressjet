# Operations report HTTP benchmark

The November 28, 2026 run printed the North Quay Operations Register from the same synthetic data.
Pressjet 0.1.0-beta.1 received native JSON and Gotenberg 9.10.3 received equivalent HTML and the same
four PNG assets. Each page contains prose, a table of 8–10 records and a chart. Poppler verified
the expected page count, the identical extracted text, all record IDs in order and one or more
images on every page. The 20-page and 200-page PDFs contain 179 and 1,799 table records respectively.

The containers each had a 1 GiB limit and shared one pinned logical CPU on a Linux x86-64 machine
with an Intel Core i7-1265U. One client sent requests serially, alternating the order after one
warm-up per engine. The published results are the medians of seven measured requests. curl's
`time_total` covers the complete HTTP request and PDF download. Pressjet's result cache was disabled.
The CLI and WebAssembly timings measure different execution paths.

[Measured requests](../../web/assets/operations-register-http.json) · [CLI measurements](../../web/assets/operations-register-metrics.json)

## Reproduce

Run from the repository root on Linux with Docker, Node.js 22+, Python 3, curl and Poppler. Set
`BENCH_CPU` to an available logical CPU (the original run used CPU 2).

```sh
BENCH_CPU=2
work=$(mktemp -d)
export PRESSJET_COMPARE_KEY="$(openssl rand -hex 32)"
docker run -d --name pressjet-report-native --cpuset-cpus "$BENCH_CPU" --cpus 1 \
  --memory 1g --memory-swap 1g -p 127.0.0.1:18982:8080 \
  -e PRESSJET_API_KEY="$PRESSJET_COMPARE_KEY" -e PRESSJET_CACHE_BYTES=0 -e PRESSJET_WORKERS=1 \
  ghcr.io/tonysantana1492/pressjet:0.1.0-beta.1
docker run -d --name pressjet-report-gotenberg --cpuset-cpus "$BENCH_CPU" --cpus 1 \
  --memory 1g --memory-swap 1g -p 127.0.0.1:18983:3000 \
  gotenberg/gotenberg:9.10.3@sha256:a7726e0f52a4344656031393f0f61fdf35cd28aaf697c7ac3aea9519d72d726e

# Check both /health endpoints before starting the run.
curl --fail http://127.0.0.1:18982/health
curl --fail http://127.0.0.1:18983/health
for pages in 20 200; do
  node bench/operations-report/inputs.mjs "$work" "$pages"
  python3 bench/operations-report/compare.py "$work" "$pages"
done
docker stop pressjet-report-native pressjet-report-gotenberg
docker rm pressjet-report-native pressjet-report-gotenberg
```

To reproduce the CLI chart and generate the two PDF downloads, run
`taskset -c "$BENCH_CPU" node tools/site/measure-report.mjs /path/to/pressjet "$work"` with the beta
Linux binary. The driver records wall time and peak RSS from GNU time after one warm-up and nine
measured runs per size.
