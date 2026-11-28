"""Article 23 of Law RK No. 486-V as a checklist for one advertisement. Pure and deterministic; every hit is an exact quote.

Article 23 (read on adilet.zan.kz, 2026-11-28): an advertisement of flats in a house under construction must state the number
and date of the akimat permit or of the guarantee contract, and data about the developer and the authorized company.
A missing item in the text is a sign worth checking, not proof of a violation: the ad may carry it in a picture.
"""
import re

from adal.match import Complex

DATE = r"\d{1,2}[./]\d{1,2}[./]\d{2,4}|\d{4}-\d{2}-\d{2}"
PERMIT_KEYS = re.compile(r"разрешени\w*|рұқсат\w*|гаранти\w*|кепілдік\w*", re.IGNORECASE)
NUMBER = re.compile(r"(?:№|N|No\.?|нөмір\w*|номер\w*)\s*[A-Za-zА-Яа-я0-9][\w/.-]*", re.IGNORECASE)
DATE_RE = re.compile(DATE)
DEVELOPER_FORM = re.compile(r"(?:ТОО|АО|ИП|ЖШС|АҚ)\s*[«\"“]\s*[^»\"”\n]{2,40}[»\"”]", re.IGNORECASE)
DEVELOPER_WORD = re.compile(r"(?i:застройщик|құрылысшы)\s*[:\-–—]\s*[«\"“]?\s*(?:(?:ТОО|АО|ИП|ЖШС|АҚ)\s*)?[«\"“]?[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ][\w\- ]{2,40}")
AUTHORIZED = re.compile(r"уполномоченн\w+\s+компани\w+|уәкілетті\s+компания\w*", re.IGNORECASE)
WINDOW = 90
MIN_AD_LEN = 60

REQUIREMENTS = ("permit", "developer", "authorized")
LABELS = {
    "ru": {"permit": "Номер и дата разрешения акимата или договора гарантии", "developer": "Сведения о застройщике", "authorized": "Сведения об уполномоченной компании"},
    "kk": {"permit": "Әкімдік рұқсатының немесе кепілдік шартының нөмірі мен күні", "developer": "Құрылысшы туралы мәліметтер", "authorized": "Уәкілетті компания туралы мәліметтер"},
}


def _permit(text: str) -> tuple[str, str]:
    for key in PERMIT_KEYS.finditer(text):
        tail = text[key.start():key.end() + WINDOW]
        number = NUMBER.search(tail)
        if number:
            end = key.start() + number.end()
            date = DATE_RE.search(text[end:end + 40])
            if date:
                return "found", text[key.start():end + date.end()].strip()
            return "partial", text[key.start():end].strip()
    return "missing", ""


def _developer(text: str, registry: list[Complex]) -> tuple[str, str]:
    for pattern in (DEVELOPER_FORM, DEVELOPER_WORD):
        found = pattern.search(text)
        if found:
            return "found", found.group(0).strip()
    lowered = text.lower()
    for item in registry:
        name = item.developer
        if name and name != "unknown" and name.lower() in lowered:
            start = lowered.index(name.lower())
            return "found", text[start:start + len(name)]
    return "missing", ""


SALE_CUE = re.compile(r"квартир|продаж|сатылым|сатыл|жк\b|рассрочк|ипотек|бронь|пәтер", re.IGNORECASE)
CHECKED_KINDS = ("social", "upload")


def applies(kind: str, text: str) -> bool:
    """Only the developers' own publications (Instagram, uploaded files) that offer flats; catalogue pages are marketplace text."""
    return kind in CHECKED_KINDS and bool(SALE_CUE.search(text))


def check_ad(text: str, registry: list[Complex]) -> list[dict] | None:
    """None when the text is too short to be an advertisement; otherwise one entry per requirement of article 23."""
    if len(text.strip()) < MIN_AD_LEN:
        return None
    permit, developer = _permit(text), _developer(text, registry)
    authorized = AUTHORIZED.search(text)
    outcome = {"permit": permit, "developer": developer, "authorized": ("found", authorized.group(0)) if authorized else ("missing", "")}
    return [{"id": key, "state": outcome[key][0], "quote": outcome[key][1]} for key in REQUIREMENTS]


def labels(lang: str) -> dict[str, str]:
    return LABELS["kk" if lang == "kk" else "ru"]
