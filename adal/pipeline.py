"""check(): listing text -> prediction following schemas/prediction.schema.json."""
import re
from datetime import date

from adal.evidence import validate_evidence
from adal.extract import extract
from adal.llm import LlmConfig
from adal.match import Complex, MatchResult, load_registry, match_complex
from adal.price import is_price_anomaly
from adal.risk import assess
from adal.signals import PRICE_MAX, PRICE_MIN, developer_mismatch, median_for, microdistrict_id, price_per_m2

DEPOSIT = re.compile(r"первоначальн\w* взнос|перв\w* взнос|бастапқы жарна|алғашқы жарна", re.IGNORECASE)
PER_M2 = re.compile(r"(тг|₸|тенге)\s*/?\s*м[²2]|за\s*м[²2]|м[²2]\s*[-–—]\s*\d", re.IGNORECASE)
MONTHLY = re.compile(r"в месяц|ай сайын|ежемесячн|помесячн", re.IGNORECASE)

QUESTIONS = {
    "ru": ["Каков точный адрес корпуса или очереди?", "Какой договор предлагают и с кем (ДДУ, бронь, предварительный)?",
           "Какую сумму и в какой срок нужно заплатить?", "Каким документом подтверждено право принимать деньги (разрешение акимата, гарантия КЖК, решение банка)?",
           "Под каким номером объект значится в реестре на homeportal.kz?"],
    "kk": ["Корпустың немесе кезектің нақты мекенжайы қандай?", "Қандай шарт және кіммен ұсынылады (ҮҚШ, бронь, алдын ала шарт)?",
           "Қанша сома және қандай мерзімде төленуі керек?", "Ақша қабылдау құқығын қандай құжат растайды (әкімдік рұқсаты, ТҮК кепілдігі, банк шешімі)?",
           "Нысан homeportal.kz реестрінде қандай нөмірмен тұр?"],
}
EXPLAIN = {
    "red": ("Высокий риск: на дату объявления основание привлечения денег не подтверждено, а предложена схема без защиты.",
            "Қауіп жоғары: хабарландыру күніне қаражат тартуға негіз расталмаған, ал қорғалмаған схема ұсынылған."),
    "yellow": ("Есть риски: основание привлечения денег не подтверждено или найден признак расхождения.",
               "Тәуекелдер бар: қаражат тартуға негіз расталмаған немесе сәйкессіздік белгісі табылды."),
    "green": ("Явных рисков не найдено: основание продажи подтверждено записью реестра.",
              "Айқын тәуекел табылмады: сату негіздемесі реестр жазбасымен расталған."),
    "not_applicable": ("Дом введён в эксплуатацию: проверка долевого участия не применяется.",
                       "Үй пайдалануға берілген: үлестік қатысуды тексеру қолданылмайды."),
    "insufficient_data": ("Данных недостаточно для вывода.", "Қорытынды үшін деректер жеткіліксіз."),
}


def _missing(match_status: str, mention: str, in_period: bool, as_of: date, has_item: bool) -> tuple[str, str]:
    if match_status == "not_found":
        return (f"ЖК «{mention or 'из объявления'}» не найден в реестре на {as_of.isoformat()}.", f"«{mention or 'хабарландыру'}» ТК {as_of.isoformat()} күніне реестрде табылмады.")
    if has_item and not in_period:
        return (f"в реестре нет записи на дату объявления ({as_of.isoformat()}).", f"реестрде хабарландыру күніне ({as_of.isoformat()}) жазба жоқ.")
    return ("в объявлении не указан ЖК, корпус или очередь.", "хабарландыруда ТК, корпус немесе кезек көрсетілмеген.")


def build_advice(risk: str, *, match_status: str, mention: str, in_period: bool, as_of: date, has_item: bool) -> tuple[str, str]:
    ru, kk = EXPLAIN[risk]
    if risk == "insufficient_data":
        miss_ru, miss_kk = _missing(match_status, mention, in_period, as_of, has_item)
        ru, kk = f"{ru} Не хватает: {miss_ru}", f"{kk} Жетіспейді: {miss_kk}"
    count = 5 if risk in ("red", "yellow", "insufficient_data") else 3
    return (f"{ru} " + " ".join(QUESTIONS["ru"][:count]), f"{kk} " + " ".join(QUESTIONS["kk"][:count]))


COMPLEX_PHRASE = re.compile(r"(?:ЖК|жк|ТҮК|тұрғын үй кешені)\s*[«\"“]?([^\n,.:;»\"”]{2,40})")


def _lookup_key(text: str) -> str:
    found = COMPLEX_PHRASE.search(text)
    return (found.group(1).strip() if found else "")


def _price_kind(text: str, flags: dict[str, str], price_kzt: float | None = None, area_m2: float | None = None) -> str:
    """Meaning of the price: from the wording; a card sum with no wording counts as full only when sum / area is a plausible m2 price."""
    if not price_kzt:   # price_kind is the meaning of the card sum (brief 5.1); no card sum, nothing to interpret
        return "unknown"
    kinds = {k for k, hit in (("full", PER_M2.search(text)), ("deposit", DEPOSIT.search(text)),
                              ("monthly", MONTHLY.search(text))) if hit}
    if len(kinds) == 1:
        return kinds.pop()
    if len(kinds) > 1:
        return "full" if price_kzt is None and "full" in kinds else "unknown"
    if price_kzt and area_m2 and area_m2 > 0 and PRICE_MIN <= price_kzt / area_m2 <= PRICE_MAX:
        return "full"
    return "unknown"


def _number(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def _median_fields(median: tuple[int, str], month: str) -> dict:
    district, _, period = median[1].partition(" ")
    return {"median_kzt_m2": median[0], "district_id": district, "listing_month": month, "median_period": period}


def _price_signal(text: str, price_kind: str, price_kzt: float | None, area_m2: float | None, median: tuple[int, str] | None,
                  month: str = "") -> dict | None:
    """price_anomaly evidence: the card's full price and area first (brief, 5.1), else a price per m2 stated in the text."""
    if not median:
        return None
    if price_kind == "full" and price_kzt and area_m2:
        if not is_price_anomaly(int(price_kzt), area_m2, median[0]):
            return None
        return {"flag": "price_anomaly", "type": "calculation", "field": "price_kzt / area_m2 < 0.75 * median_kzt_m2",
                "value": {"price_kzt": price_kzt, "area_m2": area_m2, "price_kzt_m2": round(price_kzt / area_m2), **_median_fields(median, month)}}
    stated = price_per_m2(text)
    if not stated or not is_price_anomaly(stated[0], 1, median[0]):
        return None
    return {"flag": "price_anomaly", "type": "calculation", "quote": stated[1], "field": "price_kzt_m2 < 0.75 * median_kzt_m2",
            "value": {"price_kzt_m2": stated[0], **_median_fields(median, month)}}


def _registry_evidence(item: Complex, flags: tuple[str, ...]) -> list[dict]:
    """Dated registry rows behind the verdict (brief 5.3): no_permit / completed when flagged, else the plain record."""
    labels = {"basis_status": "no_permit" if "no_permit" in flags else "registry",
              "construction_status": "completed" if "completed" in flags else "registry"}
    fields = ["basis_status", "construction_status"] + (["developer"] if "developer_mismatch" in flags else [])
    return [
        {"flag": labels.get(field, "developer_mismatch"), "type": "registry", "complex_id": item.complex_id,
         "source_ref": item.source_ref.split(";")[0], "field": field, "value": getattr(item, field)}
        for field in fields
    ]


def check(text: str, *, listing_id: str = "-", published_at: str | None = None,
          registry: list[Complex] | None = None, llm: LlmConfig | None = None,
          flags_override: dict[str, str] | None = None, price_kzt=None, area_m2=None, district_id: str | None = None,
          prices: tuple | None = None) -> dict:
    registry = registry if registry is not None else load_registry()
    as_of = date.fromisoformat(published_at) if published_at else date.today()
    match: MatchResult = match_complex(text, registry)
    item = match.complex
    if item:   # a complex can have several versions: judge the ad by the record that was valid on its date
        versions = [c for c in registry if c.complex_id == item.complex_id]
        item = next((c for c in reversed(versions) if c.valid_on(as_of)), item)
    in_period = bool(item) and item.valid_on(as_of)
    identified = match.status == "matched"          # the complex is recognised
    use_registry = identified and in_period          # a registry row is valid on the listing date; otherwise the basis is unknown

    flags_quotes, engine = (flags_override, "override") if flags_override is not None else extract(text, llm)
    price_kzt, area_m2 = _number(price_kzt), _number(area_m2)
    price_kind = _price_kind(text, flags_quotes, price_kzt, area_m2)
    district_id = district_id or (microdistrict_id(item.address) if item else None)   # the complex's microdistrict when the listing names none
    price_evidence = _price_signal(text, price_kind, price_kzt, area_m2, median_for(as_of.isoformat(), district_id, prices), as_of.isoformat()[:7])
    anomaly = price_evidence is not None
    mismatch = developer_mismatch(text, item.developer) if use_registry else ""
    result = assess(
        match_status="matched" if identified else match.status,
        construction_status=item.construction_status if use_registry else "unknown",
        basis_status=item.basis_status if use_registry else "unknown",
        text_flags=frozenset(flags_quotes), developer_mismatch=bool(mismatch), price_anomaly=anomaly,
    )

    evidence = [{"flag": f, "type": "text", "quote": q} for f, q in flags_quotes.items() if f in result.flags]
    if "price_anomaly" in result.flags:
        evidence.append(price_evidence)
    if "developer_mismatch" in result.flags:
        evidence.append({"flag": "developer_mismatch", "type": "text", "quote": mismatch, "field": "developer", "value": item.developer})
    if use_registry:
        evidence += _registry_evidence(item, tuple(result.flags))
    lookup_key = _lookup_key(text)
    if match.status == "not_found":
        evidence.append({"flag": "unknown_object", "type": "lookup", "keys": [lookup_key], "match_status": "not_found", "registry_as_of": as_of.isoformat()})
    problems = validate_evidence(text, evidence)
    advice_ru, advice_kk = build_advice(result.risk, match_status="matched" if identified else match.status, mention=lookup_key, in_period=in_period, as_of=as_of, has_item=bool(item))
    return {
        "listing_id": listing_id,
        "complex_id": item.complex_id if identified else None,
        "match_status": "matched" if identified else match.status,
        "match_confidence": match.confidence if identified else 0.0,
        "construction_scope": result.construction_scope,
        "price_kind": price_kind,
        "flags": list(result.flags),
        "risk": result.risk,
        "evidence": evidence,
        "advice_ru": advice_ru,
        "advice_kk": advice_kk,
        "_engine": engine,
        "_evidence_problems": problems,
    }


def listing_kwargs(row: dict) -> dict:
    """The brief's listing fields (5.1) passed to check(); missing or empty fields are simply absent."""
    return {"listing_id": str(row.get("listing_id", "-")), "published_at": row.get("date") or row.get("published_at") or None,
            "price_kzt": row.get("price_kzt"), "area_m2": row.get("area_m2"), "district_id": row.get("district_id")}


def public_prediction(prediction: dict) -> dict:
    return {k: v for k, v in prediction.items() if not k.startswith("_")}
