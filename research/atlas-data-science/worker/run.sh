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
part1=$(python3 fetch_repair_model.py "$work")
# Extend only the disposable pinned worker checkout with this branch's local model ID.
python3 - <<'PY'
import os
from pathlib import Path
path = Path(os.environ["PYTHONPATH"]) / "engine.py"
source = path.read_text()
needle = '"local": {"3b":'
if source.count(needle) != 1:
    raise RuntimeError("Pinned worker model registry changed")
path.write_text(source.replace(needle, '"local": {"14b":"qwen2.5-coder-14b-instruct-q4_k_m","3b":'))
PY
server=$(find "$work" -name llama-server -type f -print -quit)
env -i PATH="$PATH" LD_LIBRARY_PATH="$(dirname "$server")" "$server" --model "$work/$part1" --host 127.0.0.1 --port 17991 --ctx-size 4096 --threads 4 --n-gpu-layers 0 --alias qwen2.5-coder-14b-instruct-q4_k_m >"$work/server.log" 2>&1 &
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
print(run(root=Path.cwd(), transport=transport, env={"ATLAS_AI_LIVE":"1","ATLAS_LOCAL_ONLY":"1","ATLAS_LOCAL_MODEL":"14b"}))
PY
