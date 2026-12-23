#!/usr/bin/env bash
# Build the command-line encoder and the WebAssembly module with its JavaScript into dist/.
set -euo pipefail
cd "$(dirname "$0")"
blood="${BLOOD:-$(command -v blood || echo "$HOME/.blood/bin/blood")}"
mkdir -p dist
"$blood" build bwebp.main --release --opt 3 -o dist/bwebp
"$blood" build bwebp.encode_into --target wasm32-unknown-unknown --emit cdylib -o dist/bwebp.wasm
cp bwebp.js dist/
