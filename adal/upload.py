"""Specialist upload: a JSONL file of listings becomes a table 'ads for review' (brief: summary from an uploaded JSONL)."""
import json

from adal.match import Complex
from adal.pipeline import check, public_prediction

MAX_LINES = 2000
PRIORITY = {"red": "high", "yellow": "medium"}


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
        items.append({"id": "u:" + lid, "kind": "upload", "source": "JSONL", "url": "", "title": (body.splitlines() or [""])[0][:110], "text": body,
                      "published_at": row.get("published_at"), "fetched_at": now, "prediction": prediction,
                      "priority": PRIORITY.get(prediction["risk"], "low")})
    return items, errors
