"""Durable state in a private Hugging Face dataset: registry, residents' queue, audit log, Solana anchors, feed, uploads.

A serverless or container host has no lasting disk. With HF_DATASET and HF_TOKEN set, the server pulls these files into its
state folder (adal/state.py) and pushes every file it changed after the request that changed it. Without them nothing happens:
`make predict`, tests and local runs never touch the network. Standard library only (the HF Hub HTTP API).
"""
import base64
import hashlib
import json
import os
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from adal import state

HUB = "https://huggingface.co"
MAX_AGE_S = 20          # re-read the store when the local copy is older (another server instance may have written)
PARALLEL = 6           # files downloaded at once when several changed
_LOCK = threading.Lock()
_seen: dict[str, float | None] = {}
_pulled_at = 0.0


def enabled() -> bool:
    return bool(os.environ.get("HF_DATASET", "").strip() and os.environ.get("HF_TOKEN", "").strip())


def _request(url: str, data: bytes | None = None, content_type: str = "application/json", timeout: int = 30):
    headers = {"Authorization": f"Bearer {os.environ['HF_TOKEN'].strip()}"}
    if data is not None:
        headers["Content-Type"] = content_type
    return urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET"), timeout=timeout)


def _stamp(name: str) -> float | None:
    target = state.DIR / name
    return target.stat().st_mtime if target.exists() else None


def _blob_id(content: bytes) -> str:
    """Git blob id, the "oid" the Hub lists for a plain file: lets us compare without downloading."""
    return hashlib.sha1(b"blob %d\0" % len(content) + content).hexdigest()


def _remote_ids(repo: str) -> dict[str, tuple[str, str]] | None:
    """name -> (kind, id) for every stored file in one request; kind is "git" (blob sha1) or "lfs" (sha256). None on error."""
    try:
        with _request(f"{HUB}/api/datasets/{repo}/tree/main") as response:
            entries = json.load(response)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
        print(f"hfsync: tree: {type(error).__name__}")
        return None
    return {e["path"]: (("lfs", e["lfs"]["oid"]) if e.get("lfs") else ("git", e["oid"])) for e in entries if e.get("type") == "file"}


def _same(target, kind: str, oid: str) -> bool:
    if not target.exists():
        return False
    content = target.read_bytes()
    return (hashlib.sha256(content).hexdigest() if kind == "lfs" else _blob_id(content)) == oid


def _download(repo: str, name: str) -> str | None:
    try:
        with _request(f"{HUB}/datasets/{repo}/resolve/main/{name}") as response:
            content = response.read()
        target = state.path(name)
        if not target.exists() or target.read_bytes() != content:
            target.write_bytes(content)
            return name
    except urllib.error.HTTPError as error:
        if error.code != 404:
            print(f"hfsync: pull {name}: http {error.code}")
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        print(f"hfsync: pull {name}: {type(error).__name__}")
    return None


def pull() -> list[str]:
    """Copy the stored files over the local state; a file missing in the store keeps its local (shipped) version.

    One listing request tells which files differ from the local copy; only those are downloaded, in parallel. Before this,
    every request older than MAX_AGE_S re-downloaded all files one by one (about 0.7 s each), which made login and the
    journal wait several seconds."""
    global _pulled_at
    if not enabled():
        return []
    repo = os.environ["HF_DATASET"].strip()
    remote = _remote_ids(repo)
    if remote is None:
        wanted = list(state.NAMES)
    else:
        wanted = [name for name in state.NAMES if name in remote and not _same(state.path(name), *remote[name])]
    with ThreadPoolExecutor(max_workers=max(1, min(len(wanted), PARALLEL))) as pool:
        got = [name for name in pool.map(lambda name: _download(repo, name), wanted) if name]
    with _LOCK:
        _seen.update({name: _stamp(name) for name in state.NAMES})
        _pulled_at = time.time()
    return got


def stale() -> bool:
    return enabled() and time.time() - _pulled_at > MAX_AGE_S


def push_changed() -> list[str]:
    """One commit with every state file changed since the last pull or push."""
    if not enabled():
        return []
    with _LOCK:
        changed = [name for name in state.NAMES if _stamp(name) is not None and _stamp(name) != _seen.get(name)]
        if not changed:
            return []
        lines = [{"key": "header", "value": {"summary": "state: " + ", ".join(changed), "description": ""}}]
        lines += [{"key": "file", "value": {"content": base64.b64encode((state.DIR / name).read_bytes()).decode(), "path": name, "encoding": "base64"}}
                  for name in changed]
        body = "\n".join(json.dumps(line) for line in lines).encode()
        try:
            with _request(f"{HUB}/api/datasets/{os.environ['HF_DATASET'].strip()}/commit/main", body, "application/x-ndjson", timeout=60):
                pass
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            print(f"hfsync: push: {type(error).__name__}")
            return []
        _seen.update({name: _stamp(name) for name in changed})
        return changed
