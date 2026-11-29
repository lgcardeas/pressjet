#!/usr/bin/env bash
# Prepare the files served by the static PDF playground. Run from the repository root.
set -euo pipefail
wasm=${1:-target/wasm32-wasip1/release/examples/browser-render.wasm}
runtime=web/assets/runtime
mkdir -p "$runtime/wasi" "$runtime/licenses"
npm ci --prefix tools/site --ignore-scripts --no-audit --no-fund
shim=tools/site/node_modules/@bjorn3/browser_wasi_shim
cp "$shim"/dist/*.js "$runtime/wasi/"
cp "$shim/LICENSE-MIT" "$runtime/licenses/wasi-shim.txt"
cp LICENSE.md "$runtime/licenses/engine.md"
cp NOTICE THIRD-PARTY-LICENSES.txt LICENSES/Apache-2.0.txt crates/pressjet-engine/fonts/*.txt "$runtime/licenses/"
cp "$wasm" "$runtime/pressjet.wasm"
cp sdks/typescript/dist/esm/template.js "$runtime/template.js"

# Serve the syntax highlighter locally with only the grammars the site uses.
highlight=tools/site/node_modules/@highlightjs/cdn-assets
mkdir -p "$runtime/highlight/languages"
cp "$highlight/es/core.min.js" "$runtime/highlight/"
for language in bash go javascript json php python typescript xml; do
  cp "$highlight/es/languages/$language.min.js" "$runtime/highlight/languages/"
done
cp "$highlight/LICENSE" "$runtime/licenses/highlight.js.txt"
