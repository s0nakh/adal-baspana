"""check(): listing text -> prediction following schemas/prediction.schema.json."""
import re
from datetime import date

from adal.evidence import validate_evidence
from adal.extract import extract
from adal.llm import LlmConfig
from adal.match import Complex, MatchResult, load_registry, match_complex
from adal.risk import assess

DEPOSIT = re.compile(r"первоначальн\w* взнос|бастапқы жарна", re.IGNORECASE)
PER_M2 = re.compile(r"(тг|₸|тенге)\s*/?\s*м[²2]|за\s*м[²2]|м[²2]\s*[-–—]\s*\d", re.IGNORECASE)
MONTHLY = re.compile(r"в месяц|ай сайын|ежемесячн", re.IGNORECASE)

ADVICE = {
    "red": (
        "Высокий риск: застройщик не имеет подтверждённого разрешения или гарантии, а продаёт по схеме, которая "
        "не защищает ваши деньги. Не вносите бронь и предоплату. Проверьте объект в реестре на homeportal.kz.",
        "Қауіп жоғары: құрылыс компаниясының рұқсаты не кепілдігі расталмаған, ал төлем схемасы ақшаңызды қорғамайды. "
        "Бронь мен алдын ала төлем төлемеңіз. Объектіні homeportal.kz реестрінен тексеріңіз.",
    ),
    "yellow": (
        "Есть риски: проверьте разрешение на привлечение денег дольщиков и договор. Требуйте договор долевого "
        "участия, а не бронь или предварительный договор.",
        "Тәуекелдер бар: үлескерлердің ақшасын тартуға рұқсатты және шартты тексеріңіз. Бронь емес, үлестік қатысу "
        "шартын талап етіңіз.",
    ),
    "green": (
        "Явных рисков не найдено: основание продажи подтверждено. Сверьте реквизиты в договоре с реестром.",
        "Айқын тәуекел табылмады: сату негіздемесі расталған. Шарт деректемелерін реестрмен салыстырыңыз.",
    ),
    "insufficient_data": (
        "Данных недостаточно: ЖК не найден в реестре или период не покрыт. Запросите у продавца номер объекта в "
        "реестре и документ-основание.",
        "Деректер жеткіліксіз: ТК реестрде табылмады немесе кезең қамтылмаған. Сатушыдан реестрдегі нөмірді және "
        "негіздеме құжатын сұраңыз.",
    ),
    "not_applicable": (
        "Дом введён в эксплуатацию: схемы долевого строительства не применяются. Проверьте права собственности.",
        "Үй пайдалануға берілген: үлестік құрылыс схемалары қолданылмайды. Меншік құқығын тексеріңіз.",
    ),
}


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
    matched = match.status == "matched" and in_period

    flags_quotes, engine = (flags_override, "override") if flags_override is not None else extract(text, llm)
    result = assess(
        match_status="matched" if matched else ("insufficient_data" if match.status == "matched" else match.status),
        construction_status=item.construction_status if matched else "unknown",
        basis_status=item.basis_status if matched else "unknown",
        text_flags=frozenset(flags_quotes), developer_mismatch=False, price_anomaly=False,
    )

    evidence = [{"flag": f, "type": "text", "quote": q} for f, q in flags_quotes.items() if f in result.flags]
    if matched:
        evidence += _registry_evidence(item)
        evidence.append({"flag": "lookup", "type": "lookup", "value": f"matched by name {match.mention!r}"})
    problems = validate_evidence(text, evidence)
    advice_ru, advice_kk = ADVICE[result.risk]
    return {
        "listing_id": listing_id,
        "complex_id": item.complex_id if matched else None,
        "match_status": "matched" if matched else ("insufficient_data" if match.status == "matched" else match.status),
        "match_confidence": match.confidence if matched else 0.0,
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
