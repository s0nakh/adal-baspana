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
    r"|бесплатн|тегін|қабылдамаймыз|рассрочк\w*\s+нет|нет\s+рассрочк|в\s+статье|опасн|осторожн|предупрежда|мошенн|незаконн|қауіпті|абай\s+болыңыз",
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


@lru_cache(maxsize=1)
def medians() -> tuple[tuple[str, int, str], ...]:
    with open(PRICES_PATH, encoding="utf-8", newline="") as handle:
        return tuple(sorted(((r["month"], int(r["median_kzt_m2"]), r["district_id"]) for r in csv.DictReader(handle)), reverse=True))


def median_for(as_of: str) -> tuple[int, str] | None:
    """Median for the month of the listing, else the latest month before it, else the earliest known (city level: no district data)."""
    month = as_of[:7]
    rows = medians()
    row = next((r for r in rows if r[0] <= month), rows[-1] if rows else None)
    return (row[1], f"{row[2]} {row[0]}") if row else None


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
