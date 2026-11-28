#!/bin/sh
# Builds a static Linux binary of the server in a container, for tests and local runs:
# target/static/release/pressjet. Cargo's downloads are kept in the Docker volume
# `pressjet-cargo-registry` between builds.
set -eu

root=$(cd "$(dirname "$0")/.." && pwd)

docker run --rm \
  -v "$root":/app -w /app \
  -v pressjet-cargo-registry:/usr/local/cargo/registry \
  -e CARGO_TARGET_DIR=/app/target/static \
  rust:1.100-alpine \
  sh -c 'apk add --no-cache musl-dev >/dev/null && cargo build --release --locked -p pressjet-server'

echo "$root/target/static/release/pressjet"
