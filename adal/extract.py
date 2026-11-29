"""Payment-scheme extraction: deterministic rules and an LLM proposer whose quotes are verified."""
import json
import re

from adal.evidence import validate_evidence
from adal.llm import LlmConfig, LlmUnavailable, chat
from adal.signals import negated

SCHEME_FLAGS = ("preliminary_contract", "early_booking", "direct_installment", "share_scheme")

RULES = {
    "early_booking": re.compile(r"бронь|бронир|броньд|брондау|брондап", re.IGNORECASE),
    "direct_installment": re.compile(
        r"рассрочк|бөліп төлеу|бөліп төлем|первоначальн\w* взнос|бастапқы жарна|пайызсыз|без процентов", re.IGNORECASE
    ),
    "preliminary_contract": re.compile(r"предварительн\w* договор|алдын ала шарт|пдкп|резервирован", re.IGNORECASE),
    "share_scheme": re.compile(r"\bдду\b|долев\w+|үлестік|инвестиционн\w+ (договор|соглаш)|уступк\w+ (права|требован)", re.IGNORECASE),
}

PROMPT = (
    "Ты проверяешь текст объявления о продаже квартиры в новостройке. Найди ТОЛЬКО схемы оплаты из списка: "
    "preliminary_contract (предварительный договор), early_booking (бронь, резервирование), "
    "direct_installment (рассрочка напрямую от застройщика, первоначальный взнос с беспроцентной рассрочкой), "
    "share_scheme (долевое участие, инвестиционный договор, уступка права требования). "
    "Ипотека через банк и оплата наличными — НЕ схемы. Для каждой найденной схемы дай дословную цитату "
    "из текста (скопируй символ в символ). Ответ строго JSON без пояснений: "
    '{"flags":[{"flag":"...","quote":"..."}]}. Если схем нет: {"flags":[]}.\n\nТЕКСТ:\n'
)


def _line_around(text: str, start: int, end: int) -> str:
    """The clause that carries the trigger: from the previous ':' '.' ';' '!' or newline to the next '.' ';' '!' or newline."""
    begin = max(text.rfind(ch, 0, start) for ch in "\n:;!") + 1
    begin = max(begin, text.rfind(". ", 0, start) + 2 if text.rfind(". ", 0, start) != -1 else 0)
    stops = [i for i in (text.find(ch, end) for ch in "\n;!") if i != -1]
    dot = text.find(". ", end)
    stops += [dot] if dot != -1 else []
    stop = min(stops) if stops else len(text)
    return text[begin:stop].strip()


def extract_rules(text: str) -> dict[str, str]:
    """flag -> exact quote (a full line of the listing containing the trigger)."""
    found: dict[str, str] = {}
    for flag, pattern in RULES.items():
        for match in pattern.finditer(text):
            clause = _line_around(text, match.start(), match.end())
            if not negated(clause):  # "бронь бесплатная", "рассрочки нет", "в статье: бронь опасна" are not offers
                found[flag] = clause
                break
    return found


def gate(flag: str, quote: str) -> bool:
    """Second verifier layer: a quote must contain vocabulary that actually evidences this flag."""
    return bool(RULES[flag].search(quote))


def _parse_json(raw: str) -> list[dict]:
    block = re.search(r"\{.*\}", raw, re.DOTALL)
    if not block:
        return []
    try:
        data = json.loads(block.group(0))
    except json.JSONDecodeError:
        return []
    items = data.get("flags", []) if isinstance(data, dict) else []
    return [i for i in items if isinstance(i, dict)]


def extract_llm(text: str, config: LlmConfig) -> tuple[dict[str, str], list[str]]:
    """Return (verified flag->quote, rejected reasons). Unverifiable claims are dropped, never trusted."""
    raw = chat(config, [{"role": "user", "content": PROMPT + text}])
    accepted: dict[str, str] = {}
    rejected: list[str] = []
    for item in _parse_json(raw):
        flag, quote = item.get("flag"), item.get("quote", "")
        if flag not in SCHEME_FLAGS:
            rejected.append(f"unknown flag {flag!r}")
            continue
        errors = validate_evidence(text, [{"flag": flag, "type": "text", "quote": quote}])
        if errors:
            rejected.extend(errors)
        else:
            accepted.setdefault(flag, quote)
    return accepted, rejected


def extract(text: str, config: LlmConfig | None = None) -> tuple[dict[str, str], str]:
    """Hybrid: rules plus verified LLM output. Returns (flag->quote, engine used)."""
    found = extract_rules(text)
    if config is None or not config.api_key:
        return found, "rules"
    try:
        verified, _ = extract_llm(text, config)
    except LlmUnavailable:
        return found, "rules"
    for flag, quote in verified.items():
        if gate(flag, quote):
            found.setdefault(flag, quote)
    return found, "rules+llm"
