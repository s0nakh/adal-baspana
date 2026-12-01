"""Specialist upload: a JSONL file of listings becomes a table 'ads for review' (brief: summary from an uploaded JSONL)."""
import csv
import io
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


TEXT_KEYS = ("text", "post_text", "caption", "content", "message", "body", "текст", "текст объявления", "мәтін")
ID_KEYS = ("listing_id", "id", "post_id", "номер", "id объявления")
DATE_KEYS = ("published_at", "date", "published", "дата", "дата публикации", "күні")
URL_KEYS = ("url", "link", "source_url", "ссылка", "сілтеме")


def _pick(row: dict, keys: tuple[str, ...]):
    lowered = {str(k).strip().lower(): v for k, v in row.items()}
    return next((lowered[k] for k in keys if lowered.get(k) not in (None, "")), None)


def _rows(text: str) -> list[tuple[int, dict | Exception]]:
    """Rows of a JSONL file, a JSON array or a CSV table saved from Excel (comma, semicolon or tab), each with its line number."""
    text = text.lstrip("\ufeff")
    head = text.lstrip()[:1]
    if head == "[":
        try:
            data = json.loads(text)
            return [(i, row if isinstance(row, dict) else TypeError("not an object")) for i, row in enumerate(data, start=1)]
        except ValueError as error:
            return [(1, error)]
    if head == "{":
        out = []
        for number, line in enumerate(text.splitlines(), start=1):
            if line.strip():
                try:
                    row = json.loads(line)
                    out.append((number, row if isinstance(row, dict) else TypeError("not an object")))
                except ValueError as error:
                    out.append((number, error))
        return out
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    return [(number, row) for number, row in enumerate(reader, start=2) if any((v or "").strip() for v in row.values() if isinstance(v, str))]


def parse_jsonl(text: str, registry: list[Complex], *, now: str) -> tuple[list[dict], list[str]]:
    items, errors = [], []
    for number, row in _rows(text):
        if len(items) >= MAX_LINES:
            errors.append(f"line {number}: limit {MAX_LINES} reached")
            break
        if isinstance(row, Exception):
            errors.append(f"line {number}: {type(row).__name__}")
            continue
        body = str(_pick(row, TEXT_KEYS) or "").strip()
        if not body:
            errors.append(f"line {number}: no text column ({', '.join(TEXT_KEYS[:3])})")
            continue
        row = {"listing_id": _pick(row, ID_KEYS), "published_at": _pick(row, DATE_KEYS), "url": _pick(row, URL_KEYS)}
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
