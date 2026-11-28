#!/bin/sh
# Starts a local Pressjet server for SDK integration tests, signing with the test certificate in
# spec/fixtures (a throwaway self-signed certificate, never trusted anywhere).
#
#   scripts/test-server.sh [port]          runs in the foreground
#
# It prints the two variables the SDK test suites read:
#   PRESSJET_TEST_URL=http://127.0.0.1:<port>
#   PRESSJET_TEST_API_KEY=<key>
# The binary is target/static/release/pressjet (scripts/build-binary.sh), or PRESSJET_BINARY.
set -eu

root=$(cd "$(dirname "$0")/.." && pwd)
port=${1:-18080}
binary=${PRESSJET_BINARY:-$root/target/static/release/pressjet}
key=${PRESSJET_TEST_API_KEY:-pj_sk_test_0123456789abcdef0123456789abcdef}

if [ ! -x "$binary" ]; then
  echo "No server binary at $binary; build it with scripts/build-binary.sh" >&2
  exit 1
fi

echo "PRESSJET_TEST_URL=http://127.0.0.1:$port"
echo "PRESSJET_TEST_API_KEY=$key"

export PRESSJET_HOST=127.0.0.1
export PRESSJET_PORT="$port"
export PRESSJET_API_KEY="$key"
export PRESSJET_ACCESS_LOG=false
export PRESSJET_WORKERS=${PRESSJET_WORKERS:-2}
export PRESSJET_SIGNING_P12_BASE64="$(base64 < "$root/spec/fixtures/test-signer.p12" | tr -d '\n')"
export PRESSJET_SIGNING_P12_PASSPHRASE=pressjet-test
export PRESSJET_SIGNING_LOCATION="Test"

exec "$binary"
