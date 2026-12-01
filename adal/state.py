"""Where mutable state lives: data/ locally, ADAL_STATE_DIR on a server whose code folder is read-only (serverless hosting).

On first use a file missing in the state folder is copied from the shipped data/ folder, so the registry starts from the
version in the repository and later edits (and their history) live next to the audit log and the residents' queue.
"""
import os
import shutil
from pathlib import Path

SHIPPED = Path(__file__).resolve().parent.parent / "data"
DIR = Path(os.environ["ADAL_STATE_DIR"]) if os.environ.get("ADAL_STATE_DIR") else SHIPPED
NAMES = ("registry.csv", "registry_backup.csv", "signal_drafts.json", "specialist_chats.json", "unknown_queue.json", "audit.jsonl", "anchors.jsonl", "feed.json", "uploads.json")


def path(name: str) -> Path:
    target = DIR / name
    if DIR != SHIPPED and not target.exists() and (SHIPPED / name).exists():
        DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy(SHIPPED / name, target)
    return target
