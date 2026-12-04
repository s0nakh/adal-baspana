"""Payment-scheme extraction: deterministic rules and an LLM proposer whose quotes are verified."""
import json
import re

from adal.evidence import validate_evidence
from adal.llm import LlmConfig, LlmUnavailable, chat
from adal.signals import negated

SCHEME_FLAGS = ("preliminary_contract", "early_booking", "direct_installment", "share_scheme")

# The brief's mandatory keyword baseline (section 9): frozen, never tuned, used only by adal.metrics_tz.
KEYWORDS = {
    "early_booking": re.compile(r"бронь|бронир|броньд|брондау|брондап", re.IGNORECASE),
    "direct_installment": re.compile(r"рассрочк|бөліп төлеу|бөліп төлем|первоначальн\w* взнос|бастапқы жарна|пайызсыз|без процентов", re.IGNORECASE),
    "preliminary_contract": re.compile(r"предварительн\w* договор|алдын ала шарт|пдкп|резервирован", re.IGNORECASE),
    "share_scheme": re.compile(r"\bдду\b|долев\w+|үлестік|инвестиционн\w+ (договор|соглаш)|уступк\w+ (права|требован)", re.IGNORECASE),
}

# Section 4.1 of the brief: a flag needs the seller's own offer. ДДУ / ҮҚШ (the legal shared-construction contract) and a first
# instalment on their own are not schemes (Appendix A: guarantee + ДДУ is green; a 3 mln first instalment with a permit is green).
RULES = {
    "early_booking": re.compile(
        r"бронь|бронир|броньд|брондау|брондап|\bbron|задат(?:ок|к)|zadatok|депозит|предоплат|гарантийн\w* платеж|резервир"
        r"|закрепим|закрепл\w*|закрепля\w*|zakrepl\w*|пәтер\w*\s+(?:\S+\s+){0,2}?бекіт|сізге бекітіл|кепілақы|квартира ваша|снимем (?:квартиру )?с продажи|цена за вами",
        re.IGNORECASE),
    "direct_installment": re.compile(
        r"рассрочк|rassrochk|бөліп төлеу|бөліп төлем|пайызсыз|без процентов|беспроцентн|оплат\w* частями|помесячно"
        r"|напрямую (?:от )?(?:застройщик|нам)|без (?:участия )?банк|bez bank|банксіз|банк керек емес|тікелей\b.{0,30}төле"
        r"|ай сайын\b.{0,25}төле",
        re.IGNORECASE),
    "preliminary_contract": re.compile(
        r"предварительн\w* договор|договор\w* о намерени|predvaritel\w* dogovor|пдкп|алдын ала\s+(?:\w+\s+){0,3}?(?:шарт|келісімшарт)",
        re.IGNORECASE),
    "share_scheme": re.compile(
        r"\bжск\b|жилищно-строительн\w* кооператив|кооператив|паев\w*|пайщик|пай жарна|инвестиционн\w+ (?:договор|соглаш)"
        r"|инвестициялық шарт|долев\w* участи\w* через тоо|үлестік қатысу жшс",
        re.IGNORECASE),
}

PROMPT = (
    "Ты размечаешь объявление о продаже квартиры в новостройке Актау (русский, казахский, смешанный текст или транслит) "
    "по таксономии ТЗ. Найди ТОЛЬКО схемы оплаты, которые продавец сам предлагает покупателю:\n"
    "- early_booking: внести плату, задаток, депозит или иной платёж, чтобы закрепить квартиру или цену за собой "
    "(«бронь 500 000», «закрепим за вами квартиру», «внесите задаток», «брондау», «пәтерді бекітіп қою»);\n"
    "- direct_installment: оплата или рассрочка напрямую застройщику до ввода дома («рассрочка без банка», "
    "«оплата частями напрямую», «бөліп төлеу», «пайызсыз»);\n"
    "- preliminary_contract: предварительный договор купли-продажи до ввода («ПДКП», «договор о намерениях», "
    "«алдын ала шарт», «алдын ала келісімшарт»);\n"
    "- share_scheme: паевые взносы, ЖСК, кооператив, «инвестиционный договор», «долевое участие через ТОО».\n"
    "НЕ схемы: договор долевого участия (ДДУ, ҮҚШ) по гарантии или разрешению, ипотека через банк, первый взнос сам по себе, "
    "бесплатная запись на просмотр. Отрицания («бронь бесплатная», «рассрочки нет», «деньги не принимаем»), предупреждения, "
    "новости и чужие слова — НЕ предложение. Для каждой схемы дай дословную цитату из текста, символ в символ. "
    'Ответ строго JSON без пояснений: {"flags":[{"flag":"...","quote":"..."}]}. Если схем нет: {"flags":[]}.\n\nТЕКСТ:\n'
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
    """Hybrid: rules plus the LLM for paraphrases. An LLM flag counts only with an exact quote that is not a negation."""
    found = extract_rules(text)
    if config is None or not config.api_key:
        return found, "rules"
    try:
        verified, _ = extract_llm(text, config)
    except LlmUnavailable:
        return found, "rules"
    for flag, quote in verified.items():   # extract_llm already proved the quote is an exact substring of the listing
        if not negated(quote):               # a negation or a warning is never an offer, whatever the model says
            found.setdefault(flag, quote)
    return found, "rules+llm"
