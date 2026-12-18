"""Download only the public 14B Q4_K_M shards from one immutable revision."""
import json
import re
import sys
from pathlib import Path
from model_artifacts import fetch, download

repo = "Qwen/Qwen2.5-Coder-14B-Instruct-GGUF"
prefix = "qwen2.5-coder-14b-instruct-q4_k_m"
info = fetch("https://huggingface.co/api/models/" + repo)
revision = info["sha"]
if info.get("gated") or info.get("private") or not re.fullmatch("[0-9a-f]{40}", revision):
    raise ValueError("Invalid public model revision")
metadata = fetch(f"https://huggingface.co/api/models/{repo}/revision/{revision}?blobs=true")
if metadata["sha"] != revision:
    raise ValueError("Revision mismatch")
files = sorted([s for s in metadata["siblings"] if re.fullmatch(prefix + r"(?:-\d{5}-of-\d{5})?\.gguf", s["rfilename"])], key=lambda s: s["rfilename"])
if not files or sum(s["lfs"]["size"] for s in files) > 12_000_000_000:
    raise ValueError("Unexpected model artifacts")
for shard in files:
    name = shard["rfilename"]
    lfs = shard["lfs"]
    if not re.fullmatch("[0-9a-f]{64}", lfs["sha256"]):
        raise ValueError("Invalid artifact hash")
    download(dict(size=lfs["size"], sha256=lfs["sha256"], url=f"https://huggingface.co/{repo}/resolve/{revision}/{name}"), Path(sys.argv[1]) / name)
print(files[0]["rfilename"])
