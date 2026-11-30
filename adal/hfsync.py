"""Durable state in a private Hugging Face dataset: registry, residents' queue, audit log, Solana anchors, feed, uploads.

A serverless or container host has no lasting disk. With HF_DATASET and HF_TOKEN set, the server pulls these files into its
state folder (adal/state.py) and pushes every file it changed after the request that changed it. Without them nothing happens:
`make predict`, tests and local runs never touch the network. Standard library only (the HF Hub HTTP API).
"""
import base64
import json
import os
import threading
import time
import urllib.error
import urllib.request

from adal import state

HUB = "https://huggingface.co"
MAX_AGE_S = 20          # re-read the store when the local copy is older (another server instance may have written)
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


def pull() -> list[str]:
    """Copy the stored files over the local state; a file missing in the store keeps its local (shipped) version."""
    global _pulled_at
    if not enabled():
        return []
    repo, got = os.environ["HF_DATASET"].strip(), []
    for name in state.NAMES:
        try:
            with _request(f"{HUB}/datasets/{repo}/resolve/main/{name}") as response:
                content = response.read()
            target = state.path(name)
            if not target.exists() or target.read_bytes() != content:
                target.write_bytes(content)
                got.append(name)
        except urllib.error.HTTPError as error:
            if error.code != 404:
                print(f"hfsync: pull {name}: http {error.code}")
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            print(f"hfsync: pull {name}: {type(error).__name__}")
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
