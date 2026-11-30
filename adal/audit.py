"""Audit log of specialist-side actions: a hash chain, so removing or editing an entry breaks every later hash.

Entries hold an action code and a small detail dict (counts, file names, transaction signatures), never texts or phone numbers.
The log is kept in memory and appended to data/audit.jsonl when the file system allows (a static deployment keeps memory only).
"""
import hashlib
import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from adal import state

PATH = state.path("audit.jsonl")
GENESIS = "0" * 64
_LOCK = threading.Lock()
_ENTRIES: list[dict] = []
_LOADED = False


def _digest(prev: str, body: dict) -> str:
    return hashlib.sha256((prev + json.dumps(body, ensure_ascii=False, sort_keys=True)).encode("utf-8")).hexdigest()


def _load() -> None:
    global _LOADED
    if _LOADED:
        return
    _LOADED = True
    if PATH.exists():
        _ENTRIES.extend(json.loads(line) for line in PATH.read_text(encoding="utf-8").splitlines() if line.strip())


def reset() -> None:
    """Forget the in-memory copy; the next call reads the file again (after it was refreshed from the store)."""
    global _LOADED
    with _LOCK:
        _ENTRIES.clear()
        _LOADED = False


def log(action: str, detail: dict | None = None, actor: str = "specialist") -> dict:
    with _LOCK:
        _load()
        body = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "actor": actor, "action": action, "detail": detail or {}}
        entry = {**body, "prev": _ENTRIES[-1]["hash"] if _ENTRIES else GENESIS}
        entry["hash"] = _digest(entry["prev"], body)
        _ENTRIES.append(entry)
        try:
            with open(PATH, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError:
            pass
        return entry


def verify(entries: list[dict] | None = None) -> bool:
    rows = _ENTRIES if entries is None else entries
    prev = GENESIS
    for row in rows:
        body = {k: row[k] for k in ("ts", "actor", "action", "detail")}
        if row["prev"] != prev or row["hash"] != _digest(prev, body):
            return False
        prev = row["hash"]
    return True


def recent(limit: int = 40) -> dict:
    with _LOCK:
        _load()
        return {"entries": list(reversed(_ENTRIES[-limit:])), "total": len(_ENTRIES), "intact": verify(), "head": _ENTRIES[-1]["hash"] if _ENTRIES else GENESIS}
