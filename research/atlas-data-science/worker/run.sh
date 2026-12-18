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
python3 "$PYTHONPATH/model_artifacts.py" "$work/model.gguf" 3b
server=$(find "$work" -name llama-server -type f -print -quit)
env -i PATH="$PATH" LD_LIBRARY_PATH="$(dirname "$server")" "$server" --model "$work/model.gguf" --host 127.0.0.1 --port 17991 --ctx-size 4096 --threads 4 --n-gpu-layers 0 --alias qwen2.5-coder-3b-instruct-q4_k_m >"$work/server.log" 2>&1 &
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
print(run(root=Path.cwd(), env={"ATLAS_AI_LIVE":"1","ATLAS_LOCAL_ONLY":"1","ATLAS_LOCAL_MODEL":"3b"}))
PY
