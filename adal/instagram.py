"""Official Instagram Graph API connector (Business Discovery): public posts of business/creator accounts.

Legal route: needs a Meta developer app, an Instagram professional account of the operator and a long-lived token.
No login wall is bypassed. Without IG_ACCESS_TOKEN / IG_USER_ID this module is inert and the radar skips it.
"""
import json
import os
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

ACCOUNTS_PATH = Path(__file__).resolve().parent.parent / "data" / "instagram_accounts.json"
Transport = Callable[[str], dict]


@dataclass(frozen=True)
class GraphConfig:
    token: str
    user_id: str
    version: str = "v21.0"

    @classmethod
    def from_env(cls) -> "GraphConfig | None":
        token, user_id = os.environ.get("IG_ACCESS_TOKEN"), os.environ.get("IG_USER_ID")
        return cls(token, user_id, os.environ.get("IG_GRAPH_VERSION", "v21.0")) if token and user_id else None


def _get(url: str) -> dict:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "AdalBaspana-monitor/0.1"}), timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_posts(username: str, config: GraphConfig, *, limit: int = 25, transport: Transport = _get) -> list[dict]:
    fields = f"business_discovery.username({username}){{media.limit({limit}){{caption,permalink,timestamp,media_type,media_url,thumbnail_url}}}}"
    query = urllib.parse.urlencode({"fields": fields, "access_token": config.token})
    body = transport(f"https://graph.facebook.com/{config.version}/{config.user_id}?{query}")
    media = body.get("business_discovery", {}).get("media", {}).get("data", [])
    return [{"id": "ig:" + item["permalink"].rstrip("/").split("/")[-1], "url": item["permalink"], "account": "@" + username,
             "text": item.get("caption", ""), "published_at": (item.get("timestamp") or "")[:10] or None,
             "image": item.get("thumbnail_url") or item.get("media_url") or ""} for item in media if item.get("caption")]


def accounts() -> list[str]:
    return json.loads(ACCOUNTS_PATH.read_text(encoding="utf-8")) if ACCOUNTS_PATH.exists() else []
