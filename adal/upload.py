"""Specialist upload: a JSONL file of listings becomes a table 'ads for review' (brief: summary from an uploaded JSONL)."""
import re

from adal.match import Complex
from adal.privacy import mask
from adal.tables import excel_date, pick, read_rows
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


def parse_jsonl(text: "str | bytes", registry: list[Complex], *, now: str) -> tuple[list[dict], list[str]]:
    items, errors = [], []
    for number, row in read_rows(text):
        if len(items) >= MAX_LINES:
            errors.append(f"строка {number}: больше {MAX_LINES} записей за раз не загружается")
            break
        if isinstance(row, Exception):
            errors.append(f"строка {number}: не читается — сохраните файл как Excel (.xlsx) или CSV")
            continue
        body = mask(str(pick(row, TEXT_KEYS) or "").strip())   # phones, e-mails, IIN, cards never reach the store
        if not body:
            errors.append(f"строка {number}: нет колонки с текстом объявления — назовите её «Текст объявления» или text")
            continue
        row = {"listing_id": pick(row, ID_KEYS), "published_at": excel_date(pick(row, DATE_KEYS)) if pick(row, DATE_KEYS) else None, "url": pick(row, URL_KEYS)}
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
