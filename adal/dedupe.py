"""The same ad, told apart from a different one, even when it arrives as a screenshot (OCR), retyped or re-wrapped.

An exact fingerprint misses these: OCR reads «ЖК» as Latin «XK», a resident drops a line or adds one. Here two texts are the
same ad when nearly all words of the shorter one occur in the longer one. On the stored data the real repeats overlap by 94% and
100%, different ads of the same city by at most 57%, so the bar is set at 80%. Short texts (under MIN_WORDS words) are compared
only exactly: too few words to tell two ads apart.
"""
import re

LOOKALIKE = str.maketrans("ABCEHKMOPTXYaceopxy", "АВСЕНКМОРТХУасеорху")   # Latin letters OCR returns for Cyrillic ones
WORD = re.compile(r"\w{2,}")
SAME_SHARE = 0.8
MIN_WORDS = 8


def words(text: str) -> frozenset[str]:
    return frozenset(WORD.findall(str(text or "").translate(LOOKALIKE).casefold()))


def same_ad(first: str, second: str) -> bool:
    a, b = words(first), words(second)
    shorter = min(len(a), len(b))
    if shorter < MIN_WORDS:
        return bool(a) and a == b
    return len(a & b) / shorter >= SAME_SHARE


def find_same(text: str, items: list[dict]) -> dict | None:
    return next((item for item in items if same_ad(text, item.get("text", ""))), None)


def fold_signals(uploads: list[dict], feed_items: list[dict]) -> list[dict]:
    """What the specialist sees: one row per ad. Residents' reports of an ad already in the feed are shown on that feed row;
    repeated reports of the same ad are shown as one row with their count. Stored records stay as they are."""
    feed = list(feed_items)
    by_id = {item.get("id"): k for k, item in enumerate(feed)}
    rows: list[dict] = []
    for item in uploads:
        if item.get("kind") != "signal":
            rows.append(item)
            continue
        count = item.get("reports") or 1
        target = by_id.get(item.get("same_as"))
        if target is None:
            target = next((k for k, entry in enumerate(feed) if same_ad(item.get("text", ""), entry.get("text", ""))), None)
        if target is not None:
            entry = feed[target]
            feed[target] = {**entry, "priority": "high", "resident_reports": entry.get("resident_reports", 0) + count}
            continue
        twin = next((k for k, row in enumerate(rows) if row.get("kind") == "signal" and same_ad(item.get("text", ""), row.get("text", ""))), None)
        if twin is None:
            rows.append(item)
        else:
            rows[twin] = {**rows[twin], "reports": (rows[twin].get("reports") or 1) + count}
    return rows + feed
