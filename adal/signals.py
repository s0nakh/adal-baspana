"""Signals beyond the payment schemes: negation and warning context, price per m2 against the median, developer mismatch.

All three are deterministic and evidence-backed: a quote from the text or a calculation with its inputs.
"""
import csv
import re
from functools import lru_cache
from pathlib import Path

from adal.match import compact

# A trigger inside such a clause is not an offer: "бронь бесплатная, деньги не принимаем", "в статье говорится, что бронь опасна".
NEGATION = re.compile(
    r"не\s+(?:принима|бер[её]м|предлага|требует|нужн|вносите|платите|предусмотрен|переводите)|без\s+(?:брон|предоплат|рассрочк|первоначальн)"
    r"|бесплатн|тегін|қабылдамаймыз|төлемеңіз|бермеңіз|никаких\s+(?:брон|рассроч|предоплат|платеж)|рассрочк\w*\s+нет|нет\s+рассрочк|в\s+статье|опасн|осторожн|предупрежда|мошенн|незаконн|қауіпті|абай\s+болыңыз",
    re.IGNORECASE)
NUM = r"(\d{1,3}(?:[ \u00a0.,]\d{3})+|\d{2,7})\s*(мың|тыс\.?)?"
PRICE_M2 = re.compile(NUM + r"\s*(?:тг|₸|тенге|tg)?\.?\s*(?:-ден|-дан)?\s*(?:/|за|за\s+1)\s*(?:м²|м2|кв\.?\s*м|квадрат)", re.IGNORECASE)
PRICE_M2_KK = re.compile(r"м[²2]\s*бағасы\s*" + NUM + r"\s*(?:тг|₸|тенге)", re.IGNORECASE)
PRICE_MIN, PRICE_MAX = 50_000, 3_000_000
PRICES_PATH = Path(__file__).resolve().parent.parent / "data" / "market_prices.csv"
LEGAL = re.compile(r"(?i)\b(?:тоо|ао|ип|жшс|ақ|llp|ltd)\b|застройщик|құрылысшы|[«»\"“”:–—-]")
DEVELOPER_FORM = re.compile(r"(?:ТОО|АО|ИП|ЖШС|АҚ)\s*[«\"“]\s*[^»\"”\n]{2,40}[»\"”]", re.IGNORECASE)
DEVELOPER_WORD = re.compile(r"(?i:застройщик|құрылысшы)\s*[:\-–—]\s*[«\"“]?\s*(?:(?:ТОО|АО|ИП|ЖШС|АҚ)\s*)?[«\"“]?[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ][\w\- ]{2,40}")


def negated(clause: str) -> bool:
    return bool(NEGATION.search(clause))


def _number(raw: str, thousand: str | None) -> int:
    value = int(re.sub(r"\D", "", raw))
    return value * 1000 if thousand else value


AREA = re.compile(r"(\d{2,3}(?:[.,]\d{1,2})?)\s*(?:м²|м2|кв\.?\s*м)(?!\s*(?:бағасы|за|/))", re.IGNORECASE)
TOTAL = re.compile(r"(\d{1,3}(?:[ \u00a0.,]\d{3}){2,})\s*(?:тг|₸|тенге)?|(\d{1,3}(?:[.,]\d{1,2})?)\s*(?:млн|миллион|🍋)", re.IGNORECASE)


def _total_over_area(text: str) -> tuple[int, str] | None:
    """Full price divided by area when the text states exactly one area and one total price (one flat, no ambiguity)."""
    areas = {round(float(m.group(1).replace(",", ".")), 2) for m in AREA.finditer(text)}
    totals = set()
    quotes = []
    for m in TOTAL.finditer(text):
        value = int(re.sub(r"\D", "", m.group(1))) if m.group(1) else int(float(m.group(2).replace(",", ".")) * 1_000_000)
        if value >= 1_000_000:
            totals.add(value)
            quotes.append(m.group(0).strip())
    if len(areas) != 1 or len(totals) != 1:
        return None
    area, total = areas.pop(), totals.pop()
    return round(total / area), quotes[0]


def price_per_m2(text: str) -> tuple[int, str] | None:
    """Lowest price per square metre stated in the text (the offer, e.g. a discounted or 'from' price), with its exact quote."""
    found = [(_number(m.group(1), m.group(2)), m.group(0).strip()) for p in (PRICE_M2, PRICE_M2_KK) for m in p.finditer(text)]
    found = [f for f in found if PRICE_MIN <= f[0] <= PRICE_MAX]
    if found:
        return min(found, key=lambda f: f[0])
    derived = _total_over_area(text)
    return derived if derived and PRICE_MIN <= derived[0] <= PRICE_MAX else None


def read_prices(path: Path | str = PRICES_PATH) -> tuple[tuple[str, int, str], ...]:
    """(month, median_kzt_m2, district_id) rows of a market_prices.csv in the brief's format, newest first; bad rows are skipped."""
    rows = []
    with open(path, encoding="utf-8", newline="") as handle:
        for r in csv.DictReader(handle):
            try:
                value = int(float(str(r.get("median_kzt_m2", "")).replace(" ", "")))
            except ValueError:
                continue
            month, district = str(r.get("month", "")).strip()[:7], str(r.get("district_id", "")).strip()
            if re.fullmatch(r"\d{4}-\d{2}", month) and value > 0:
                rows.append((month, value, district))
    return tuple(sorted(rows, reverse=True))


@lru_cache(maxsize=1)
def medians() -> tuple[tuple[str, int, str], ...]:
    return read_prices(PRICES_PATH)


def _window(month: str) -> tuple[str, str]:
    """The 12 full months before the listing month, as (first, last) YYYY-MM."""
    year, mon = int(month[:4]), int(month[5:7])
    last = (year, mon - 1) if mon > 1 else (year - 1, 12)
    first = (last[0] - 1, last[1] + 1) if last[1] < 12 else (last[0], 1)
    return f"{first[0]:04d}-{first[1]:02d}", f"{last[0]:04d}-{last[1]:02d}"


MICRODISTRICT = re.compile(r"(?:(?<!\w)(\d{1,2})\s*-?\s*([абвгАБВГ](?![а-яА-Я]))?(?:-?(?:й|ый|ой))?\s*(?:мкр\w*|микрорай\w*)|(?:мкр\w*|микрорай\w*)\.?\s*№?\s*(\d{1,2})(?!\d)\s*-?\s*([абвгАБВГ](?![а-яА-Я]))?)", re.IGNORECASE)
LATIN = {"а": "A", "б": "B", "в": "V", "г": "G"}


def microdistrict_id(address: str | None) -> str | None:
    """'мкрн 29а, 38/8' or '14-й микрорайон' -> 'AKTAU-MKR-29A' / 'AKTAU-MKR-14'; None when the address names no microdistrict."""
    found = MICRODISTRICT.search(address or "")
    if not found:
        return None
    number, letter = (found.group(1), found.group(2)) if found.group(1) else (found.group(3), found.group(4))
    return f"AKTAU-MKR-{int(number)}{LATIN.get((letter or '').lower(), '')}"


def median_for(as_of: str, district_id: str | None = None, rows: tuple[tuple[str, int, str], ...] | None = None) -> tuple[int, str] | None:
    """Brief: the median over the 12 full months before the listing month, for the listing's district.

    The district's rows are used when they fall in that window; otherwise the city rows. No rows at all: None, check skipped.
    """
    rows = medians() if rows is None else rows
    districts = {r[2] for r in rows}
    city = next((d for d in sorted(districts) if d.endswith("-CITY")), None)
    if city is None and len(districts) == 1:
        city = next(iter(districts))
    first, last = _window(as_of[:7])
    district = city
    values = sorted(r[1] for r in rows if r[2] == district_id and first <= r[0] <= last) if district_id in districts else []
    if values:
        district = district_id
    else:
        values = sorted(r[1] for r in rows if r[2] == city and first <= r[0] <= last)
    if not values:
        return None
    mid = len(values) // 2
    value = values[mid] if len(values) % 2 else (values[mid - 1] + values[mid] + 1) // 2  # half up, as Math.round in the JS port
    return value, f"{district} {first}..{last} ({len(values)} мес.)"


def developer_mention(text: str) -> str:
    for pattern in (DEVELOPER_FORM, DEVELOPER_WORD):
        found = pattern.search(text)
        if found:
            return found.group(0).strip()
    return ""


def developer_mismatch(text: str, registry_developer: str) -> str:
    """The developer named in the ad when it differs from the registry developer, else an empty string."""
    if not registry_developer or registry_developer == "unknown":
        return ""
    mention = developer_mention(text)
    a, b = compact(LEGAL.sub(" ", registry_developer)), compact(LEGAL.sub(" ", mention))
    if len(a) < 3 or len(b) < 3 or a in b or b in a:
        return ""
    return mention
