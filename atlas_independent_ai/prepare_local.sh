#!/usr/bin/env bash
# Public model and public CPU runtime. Verify published hashes before using either.
set -euo pipefail
test "${GITHUB_REF:-}" = refs/heads/atlas-independent-ai-engine
test "${GITHUB_REPOSITORY:-}" = babis96/Atlas-of-Power
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
curl --fail --location --silent --show-error --max-time 180 \
  'https://github.com/ggml-org/llama.cpp/releases/download/b13394/llama-b13394-bin-ubuntu-x64.tar.gz' \
  --output "$work/runtime.tar.gz"
printf '%s  %s\n' '861348ef8296efe794ab50fe249bd8b18f386bc8995dd7e0227e67f5438975ba' "$work/runtime.tar.gz" | sha256sum --check
mkdir "$work/runtime"
tar -xzf "$work/runtime.tar.gz" -C "$work/runtime"
server=$(find -L "$work/runtime" -name llama-server -type f -print -quit)
test -n "$server"
curl --fail --location --silent --show-error --max-time 240 \
  'https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF/resolve/main/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf' \
  --output "$work/model.gguf"
printf '%s  %s\n' 'cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046' "$work/model.gguf" | sha256sum --check
python3 atlas_independent_ai/local_runner.py "$(dirname "$server")" "$work/model.gguf"
