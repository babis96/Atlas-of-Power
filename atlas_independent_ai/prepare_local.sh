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
prepare_7b() {
  model_base='https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF/resolve/main'
  prefix=qwen2.5-coder-7b-instruct-q4_k_m
  part1="$prefix-00001-of-00002.gguf"
  part2="$prefix-00002-of-00002.gguf"
  curl --fail --location --silent --show-error --max-time 300 "$model_base/$part1" --output "$work/$part1" || return 1
  printf '%s  %s\n' '89f120544682078148c5a86117de9af3a65c339111262f2d3ff01d80d48b14be' "$work/$part1" | sha256sum --check || return 1
  curl --fail --location --silent --show-error --max-time 180 "$model_base/$part2" --output "$work/$part2" || return 1
  printf '%s  %s\n' '0183b3c850cfa96c31082c3af0123115300d3f62798c4448fa8f57bd0eac05e0' "$work/$part2" | sha256sum --check || return 1
}
if test "${ATLAS_HANDOFF:-}" = 1; then
  for variant in $(python3 atlas_independent_ai/autonomous_repair.py); do
    artifact="$work/model.gguf"
    if test "$variant" = 7b; then
      prepare_7b || continue
      artifact="$work/$part1"
    else
      python3 atlas_independent_ai/model_artifacts.py "$artifact" "$variant" || continue
    fi
    if ATLAS_LOCAL_MODEL="$variant" python3 atlas_independent_ai/local_runner.py "$(dirname "$server")" "$artifact"; then
        exit 0
      else
        status=$?
        case "$status" in
          71|72|73) export ATLAS_REMAINING=$((status - 70)) ;;
          74) continue ;;  # No inference call was reserved before startup failed.
          *) exit "$status" ;;
        esac
    fi
  done
  exit 1
fi
if test -z "${ATLAS_LOCAL_MODEL:-}"; then
  ATLAS_LOCAL_MODEL=$(python3 - <<'PY'
import json
from pathlib import Path
state=json.loads(Path("atlas_independent_ai/checkpoint.json").read_text())
models={"3b":"qwen2.5-coder-3b-instruct-q4_k_m","deepseek":"deepseek-coder-1.3b-instruct-q4_k_m","granite":"granite-3.3-2b-instruct-q4_k_m","7b":"qwen2.5-coder-7b-instruct-q4_k_m"}
counts={v:sum(r.get("model")==m for r in state.get("benchmarks",[])) for v,m in models.items()}
import time
order=list(models)
offset=int(time.time())//10800%len(order)
order=order[offset:]+order[:offset]
print(min(order,key=lambda v:counts[v]))
PY
  )
fi
case "$ATLAS_LOCAL_MODEL" in
  3b|deepseek|granite)
    if python3 atlas_independent_ai/model_artifacts.py "$work/model.gguf" "$ATLAS_LOCAL_MODEL"; then
      if ATLAS_LOCAL_MODEL="$ATLAS_LOCAL_MODEL" python3 atlas_independent_ai/local_runner.py "$(dirname "$server")" "$work/model.gguf"; then
        exit 0
      fi
      echo "Local runtime failed for $ATLAS_LOCAL_MODEL" >&2
    fi
    echo "Artifact verification/download failed for $ATLAS_LOCAL_MODEL; falling back to pinned 7B" >&2
    ATLAS_LOCAL_MODEL=7b ;;
  7b) ;;
  *) exit 2 ;;
esac
prepare_7b
ATLAS_LOCAL_MODEL=7b python3 atlas_independent_ai/local_runner.py "$(dirname "$server")" "$work/$part1"
