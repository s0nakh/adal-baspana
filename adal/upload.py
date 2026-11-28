"""Specialist upload: a JSONL file of listings becomes a table 'ads for review' (brief: summary from an uploaded JSONL)."""
import json
import re

from adal.match import Complex
from adal.pipeline import check, public_prediction

MAX_LINES = 2000
PLACEHOLDER = re.compile(r"<[a-z_]+>")
TITLE_LEN = 90
MIN_TITLE_LEN = 12
PRIORITY = {"red": "high", "yellow": "medium"}


def _title(body: str, listing_id: str, name: str) -> str:
    """Readable headline: the matched complex, otherwise the first line with anonymisation placeholders removed."""
    cleaned = (PLACEHOLDER.sub("", line).strip(" -–—|•·") for line in body.splitlines())
    first = next((line for line in cleaned if len(line) >= MIN_TITLE_LEN), "")
    first = re.sub(r"\s+", " ", first)[:TITLE_LEN]
    if name:
        return f"{name} · {listing_id}"
    return f"{first} · {listing_id}" if first else listing_id


def parse_jsonl(text: str, registry: list[Complex], *, now: str) -> tuple[list[dict], list[str]]:
    items, errors = [], []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        if len(items) >= MAX_LINES:
            errors.append(f"line {number}: limit {MAX_LINES} reached")
            break
        try:
            row = json.loads(line)
            body = str(row["text"]).strip()
            if not body:
                raise ValueError("empty text")
        except (ValueError, KeyError, TypeError) as error:
            errors.append(f"line {number}: {type(error).__name__}")
            continue
        lid = str(row.get("listing_id") or f"upload-{number}")
        try:
            prediction = public_prediction(check(body, listing_id=lid, published_at=row.get("published_at") or None, registry=registry))
        except ValueError:
            prediction = public_prediction(check(body, listing_id=lid, registry=registry))
        matched = next((c.names[0] for c in registry if c.complex_id == prediction.get("complex_id")), "")
        url = str(row.get("url") or "").strip()
        url = url if url.startswith(("https://", "http://")) else ""
        items.append({"id": "u:" + lid, "kind": "upload", "source": "Instagram" if "instagram.com" in url else "JSONL", "url": url, "title": _title(body, lid, matched), "text": body,
                      "published_at": row.get("published_at"), "fetched_at": now, "prediction": prediction,
                      "priority": PRIORITY.get(prediction["risk"], "low")})
    return items, errors
