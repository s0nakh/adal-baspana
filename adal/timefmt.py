"""Times are stored in UTC (the audit hash chain depends on it) and shown in Aktau time, UTC+5."""
from datetime import datetime, timedelta, timezone

AKTAU = timezone(timedelta(hours=5))
LABEL = "Актау, UTC+5"


def local(value) -> str:
    """'YYYY-MM-DD HH:MM' in Aktau time from an ISO string or a datetime; the input is returned as is when it is not a timestamp."""
    if isinstance(value, datetime):
        moment = value
    else:
        text = str(value or "").strip()
        if not text:
            return ""
        try:
            moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return text
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(AKTAU).strftime("%Y-%m-%d %H:%M")
