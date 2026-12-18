set -euo pipefail
test "$GITHUB_REF" = refs/heads/atlas-data-science-engine
test "$GITHUB_REPOSITORY" = babis96/Atlas-of-Power
export PYTHONPATH="$GITHUB_WORKSPACE/.worker/atlas_independent_ai"
cd "$GITHUB_WORKSPACE/research/atlas-data-science/worker"
mkdir -p candidates
work=$(mktemp -d)
trap 'if [[ -n ${pid:-} ]]; then kill "$pid" 2>/dev/null || true; fi; rm -rf "$work"' EXIT
curl -fsSL --max-time 180 https://github.com/ggml-org/llama.cpp/releases/download/b13394/llama-b13394-bin-ubuntu-x64.tar.gz -o "$work/runtime.tgz"
echo "861348ef8296efe794ab50fe249bd8b18f386bc8995dd7e0227e67f5438975ba  $work/runtime.tgz" | sha256sum -c -
tar -xzf "$work/runtime.tgz" -C "$work"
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
prepare_7b
server=$(find "$work" -name llama-server -type f -print -quit)
env -i PATH="$PATH" LD_LIBRARY_PATH="$(dirname "$server")" "$server" --model "$work/$part1" --host 127.0.0.1 --port 17991 --ctx-size 4096 --threads 4 --n-gpu-layers 0 --alias qwen2.5-coder-7b-instruct-q4_k_m >"$work/server.log" 2>&1 &
pid=$!
for i in {1..90}; do
  if curl -fsS http://127.0.0.1:17991/health >/dev/null 2>&1; then break; fi
  kill -0 "$pid"
  sleep 2
done
curl -fsS http://127.0.0.1:17991/health >/dev/null
python3 - <<'PY'
from pathlib import Path
from engine import run
from stages import activate
activate(Path.cwd())
from repair_diagnostics import annotate
annotate(Path.cwd())
from local_review import transport
print(run(root=Path.cwd(), transport=transport, env={"ATLAS_AI_LIVE":"1","ATLAS_LOCAL_ONLY":"1","ATLAS_LOCAL_MODEL":"7b"}))
PY
