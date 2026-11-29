"""check(): listing text -> prediction following schemas/prediction.schema.json."""
import re
from datetime import date

from adal.evidence import validate_evidence
from adal.extract import extract
from adal.llm import LlmConfig
from adal.match import Complex, MatchResult, load_registry, match_complex
from adal.price import is_price_anomaly
from adal.risk import assess
from adal.signals import developer_mismatch, median_for, price_per_m2

DEPOSIT = re.compile(r"первоначальн\w* взнос|бастапқы жарна", re.IGNORECASE)
PER_M2 = re.compile(r"(тг|₸|тенге)\s*/?\s*м[²2]|за\s*м[²2]|м[²2]\s*[-–—]\s*\d", re.IGNORECASE)
MONTHLY = re.compile(r"в месяц|ай сайын|ежемесячн", re.IGNORECASE)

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


def _price_kind(text: str, flags: dict[str, str]) -> str:
    if PER_M2.search(text):
        return "full"
    if "direct_installment" in flags and DEPOSIT.search(text):
        return "deposit"
    if MONTHLY.search(text):
        return "monthly"
    return "unknown"


def _registry_evidence(item: Complex) -> list[dict]:
    return [
        {"flag": "no_permit", "type": "registry", "complex_id": item.complex_id,
         "source_ref": item.source_ref.split(";")[0], "field": field, "value": getattr(item, field)}
        for field in ("basis_status", "construction_status")
    ]


def check(text: str, *, listing_id: str = "-", published_at: str | None = None,
          registry: list[Complex] | None = None, llm: LlmConfig | None = None,
          flags_override: dict[str, str] | None = None) -> dict:
    registry = registry if registry is not None else load_registry()
    as_of = date.fromisoformat(published_at) if published_at else date.today()
    match: MatchResult = match_complex(text, registry)
    item = match.complex
    in_period = bool(item) and item.valid_on(as_of)
    identified = match.status == "matched"          # the complex is recognised
    use_registry = identified and in_period          # a registry row is valid on the listing date; otherwise the basis is unknown

    flags_quotes, engine = (flags_override, "override") if flags_override is not None else extract(text, llm)
    price = price_per_m2(text)
    median = median_for(as_of.isoformat())
    anomaly = bool(price and median and is_price_anomaly(price[0], 1, median[0]))
    mismatch = developer_mismatch(text, item.developer) if use_registry else ""
    result = assess(
        match_status="matched" if identified else match.status,
        construction_status=item.construction_status if use_registry else "unknown",
        basis_status=item.basis_status if use_registry else "unknown",
        text_flags=frozenset(flags_quotes), developer_mismatch=bool(mismatch), price_anomaly=anomaly,
    )

    evidence = [{"flag": f, "type": "text", "quote": q} for f, q in flags_quotes.items() if f in result.flags]
    if "price_anomaly" in result.flags:
        evidence.append({"flag": "price_anomaly", "type": "calculation", "quote": price[1], "field": "price_kzt_m2 < 0.75 * median_kzt_m2",
                         "value": {"price_kzt_m2": price[0], "median_kzt_m2": median[0], "median_ref": median[1]}})
    if "developer_mismatch" in result.flags:
        evidence.append({"flag": "developer_mismatch", "type": "text", "quote": mismatch, "field": "developer", "value": item.developer})
    if use_registry:
        evidence += _registry_evidence(item)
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
        "price_kind": _price_kind(text, flags_quotes),
        "flags": list(result.flags),
        "risk": result.risk,
        "evidence": evidence,
        "advice_ru": advice_ru,
        "advice_kk": advice_kk,
        "_engine": engine,
        "_evidence_problems": problems,
    }


def public_prediction(prediction: dict) -> dict:
    return {k: v for k, v in prediction.items() if not k.startswith("_")}
