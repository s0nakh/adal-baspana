"""Evidence validation: every LLM/rule claim must be provable (brief, section 5.3)."""

REQUIRED_KEYS = {
    "text": ("quote",),
    "registry": ("complex_id", "source_ref", "field", "value"),
    "lookup": (),
    "calculation": (),
}


def _validate_one(listing_text: str, item: dict) -> str | None:
    kind = item.get("type")
    if kind not in REQUIRED_KEYS:
        return f"unknown evidence type: {kind!r}"
    missing = [key for key in REQUIRED_KEYS[kind] if not item.get(key)]
    if missing:
        return f"{item.get('flag')}: missing {', '.join(missing)}"
    if kind == "text" and item["quote"] not in listing_text:
        return f"{item.get('flag')}: quote is not an exact substring of the listing"
    return None


def validate_evidence(listing_text: str, evidence: list[dict]) -> list[str]:
    errors = (_validate_one(listing_text, item) for item in evidence)
    return [error for error in errors if error]
