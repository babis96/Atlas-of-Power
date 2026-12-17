"""Resolve public GGUF metadata and verify bytes before use."""
import hashlib
import json
import re
import urllib.request
from pathlib import Path

REPO = "Qwen/Qwen2.5-Coder-3B-Instruct-GGUF"
FILE = "qwen2.5-coder-3b-instruct-q4_k_m.gguf"
MAX_BYTES = 3_000_000_000
ALLOWED = {(REPO, FILE),
    ("TheBloke/deepseek-coder-1.3b-instruct-GGUF", "deepseek-coder-1.3b-instruct.Q4_K_M.gguf"),
    ("ibm-granite/granite-3.3-2b-instruct-GGUF", "granite-3.3-2b-instruct-Q4_K_M.gguf"),
}

def resolve(fetch, repo=REPO, filename=FILE):
    if (repo, filename) not in ALLOWED:
        raise ValueError("unapproved artifact")
    info = fetch("https://huggingface.co/api/models/" + repo + "?blobs=true")
    revision = info["sha"]
    if info.get("private") or info.get("gated") or not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("unapproved repository")
    pinned = fetch("https://huggingface.co/api/models/" + repo + "/revision/" + revision + "?blobs=true")
    if pinned["sha"] != revision or pinned.get("private") or pinned.get("gated"):
        raise ValueError("revision mismatch")
    item = next(x for x in pinned["siblings"] if x["rfilename"] == filename)
    digest = item["lfs"]["sha256"]
    size = item["lfs"]["size"]
    if not re.fullmatch("[0-9a-f]{64}", digest) or type(size) is not int or not 0 < size <= MAX_BYTES:
        raise ValueError("invalid artifact metadata")
    return {"revision":revision,"sha256":digest,"size":size,"url":"https://huggingface.co/"+repo+"/resolve/"+revision+"/"+filename}

def fetch(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read(2_000_000))

def download(meta, target):
    target = Path(target)
    tmp = target.with_suffix(".partial")
    digest = hashlib.sha256()
    count = 0
    try:
        with urllib.request.urlopen(meta["url"], timeout=60) as r, tmp.open("xb") as out:
            while chunk := r.read(1024*1024):
                count += len(chunk)
                if count > meta["size"]:
                    raise ValueError("size exceeded")
                digest.update(chunk)
                out.write(chunk)
        if count != meta["size"] or digest.hexdigest() != meta["sha256"]:
            raise ValueError("artifact verification failed")
        tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)

if __name__ == "__main__":
    import sys
    variant = sys.argv[2] if len(sys.argv) == 3 else "3b"
    choices = {"3b": (REPO, FILE), "deepseek": ("TheBloke/deepseek-coder-1.3b-instruct-GGUF", "deepseek-coder-1.3b-instruct.Q4_K_M.gguf"), "granite": ("ibm-granite/granite-3.3-2b-instruct-GGUF", "granite-3.3-2b-instruct-Q4_K_M.gguf")}
    meta = resolve(fetch, *choices[variant])
    print(json.dumps(meta), flush=True)
    if len(sys.argv) >= 2:
        download(meta, sys.argv[1])
