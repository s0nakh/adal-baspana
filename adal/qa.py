"""Grounded question answering for anything the rules do not route.

Retrieval over a small, code-authored corpus (law-article summaries, the knowledge topics, one fact card per registry
complex). With a key, the Alem Plus model may phrase the answer, but only from the retrieved passages: every claim must carry a
[n] reference, references are checked against the passages, and an answer without valid references is replaced by the passages
themselves. Without a key the passages are quoted as they are. The model never adds facts, so there is nothing to train.
"""
import re
from collections import Counter
from dataclasses import dataclass
from math import log

from adal.guide import passages as guide_passages
from adal.knowledge import LAW, SOURCES, TOPICS
from adal.llm import LlmConfig, LlmUnavailable, chat
from adal.match import KK_TO_RU, Complex

MIN_SCORE = 2.0
TOP_K = 4
STEM = 5
TOKEN = re.compile(r"[a-zа-яё]{3,}|\d{1,3}", re.IGNORECASE)
REF = re.compile(r"\[(\d{1,2})\]")
NO_DATA = "НЕТ_ДАННЫХ"
PLACE = {"актау", "мангы", "манги", "мангс"}

ARTICLES = {
    "ru": [
        ("Ст. 7 закона № 486-V: способы привлечения денег", "Деньги дольщиков можно привлекать только тремя способами: гарантия Единого оператора, участие в проекте банка второго уровня, привлечение после возведения каркаса дома. Иные способы запрещены."),
        ("Ст. 12 закона № 486-V: учёт договора", "Договор долевого участия подлежит регистрации (учёту) в акимате через единую информационную систему. Проверьте, что ваш договор учтён."),
        ("Ст. 12-1 закона № 486-V: реестр недобросовестных застройщиков", "Реестр недобросовестных застройщиков ведут местные исполнительные органы."),
        ("Ст. 18 закона № 486-V: разрешение акимата", "Для привлечения денег дольщиков по схеме с банком или после возведения каркаса нужно разрешение акимата."),
        ("Ст. 23 закона № 486-V: реклама", "В рекламе квартир в строящемся доме должны быть номер и дата разрешения акимата или договора гарантии, сведения о застройщике и об уполномоченной компании."),
        ("Ст. 41 закона № 486-V: ответственность", "За нарушение законодательства о долевом участии в жилищном строительстве предусмотрена ответственность."),
    ],
    "kk": [
        ("№ 486-V Заңының 7-бабы: қаражат тарту тәсілдері", "Үлескерлердің ақшасын тек үш тәсілмен тартуға болады: Бірыңғай оператордың кепілдігі, екінші деңгейдегі банк жобасына қатысу, үйдің каркасы тұрғызылғаннан кейін тарту. Басқа тәсілдерге тыйым салынған."),
        ("№ 486-V Заңының 12-бабы: шартты есепке алу", "Үлестік қатысу шарты әкімдікте бірыңғай ақпараттық жүйе арқылы тіркелуі (есепке алынуы) тиіс. Шартыңыздың есепке алынғанын тексеріңіз."),
        ("№ 486-V Заңының 12-1-бабы: адал емес құрылысшылар тізілімі", "Адал емес құрылысшылар тізілімін жергілікті атқарушы органдар жүргізеді."),
        ("№ 486-V Заңының 18-бабы: әкімдік рұқсаты", "Үлескерлердің ақшасын банк схемасымен немесе каркас тұрғызылғаннан кейін тарту үшін әкімдіктің рұқсаты қажет."),
        ("№ 486-V Заңының 23-бабы: жарнама", "Салынып жатқан үйдегі пәтерлер жарнамасында әкімдік рұқсатының немесе кепілдік шартының нөмірі мен күні, құрылысшы және уәкілетті компания туралы мәліметтер болуы тиіс."),
        ("№ 486-V Заңының 41-бабы: жауапкершілік", "Тұрғын үй құрылысына үлестік қатысу туралы заңнаманы бұзғаны үшін жауапкершілік көзделген."),
    ],
}
STAGE = {"ru": {"building": "строится", "completed": "сдан", "problem": "проблемный", "unknown": "стадия не определена"},
         "kk": {"building": "салынып жатыр", "completed": "пайдалануға берілген", "problem": "проблемалық", "unknown": "кезеңі анықталмаған"}}
BASIS = {"ru": {"confirmed_absent": "по официальному сообщению разрешения на привлечение денег нет", "permit": "есть разрешение акимата", "guarantee": "есть гарантия КЖК", "unknown": "основание продажи не подтверждено"},
         "kk": {"confirmed_absent": "ресми хабарлама бойынша қаражат тартуға рұқсат жоқ", "permit": "әкімдік рұқсаты бар", "guarantee": "ТҮК кепілдігі бар", "unknown": "сату негіздемесі расталмаған"}}


@dataclass(frozen=True)
class Passage:
    title: str
    text: str
    url: str


def _tokens(text: str) -> list[str]:
    return [t[:STEM] for t in TOKEN.findall(text.lower().translate(KK_TO_RU))]


def corpus(lang: str, registry: list[Complex]) -> list[Passage]:
    out = [Passage(title, text, LAW) for title, text in ARTICLES[lang]]
    for key, topic in TOPICS.items():
        body = topic[lang]
        url = SOURCES[topic["sources"][0]]["url"]
        out.append(Passage(body["title"], " ".join(body["paras"]), url))
    out += [Passage(title, text, url) for title, text, url in guide_passages(lang)]
    for item in registry:
        dev = "" if item.developer == "unknown" else f" Застройщик: {item.developer}." if lang == "ru" else f" Құрылысшы: {item.developer}."
        basis = BASIS[lang].get(item.basis_status, "")
        if "КОНФЛИКТ" in item.document_ref:   # a disputed status is never called confirmed
            basis = ("ЖК есть в официальном списке объектов без разрешения, но другие источники с этим расходятся: статус не определён, "
                     "его нужно проверить по очередям на портале КЖК") if lang == "ru" else \
                    ("ТК рұқсатсыз нысандардың ресми тізімінде бар, бірақ басқа дереккөздер оған сәйкес келмейді: мәртебесі анықталмаған, "
                     "оны ҚТК порталында кезектер бойынша тексеру керек")
        text = f"{item.names[0]}: {STAGE[lang].get(item.construction_status, '')}, {basis}. Данные на {item.valid_from}.{dev}" if lang == "ru" \
            else f"{item.names[0]}: {STAGE[lang].get(item.construction_status, '')}, {basis}. Дерек күні {item.valid_from}.{dev}"
        url = re.search(r"https?://[^\s;)]+", item.source_ref)
        out.append(Passage(item.names[0], text, url.group(0) if url else SOURCES["homeportal"]["url"]))
    return out


K1, B_LEN, GROUNDED_SHARE = 1.4, 0.75, 0.7
SENTENCE = re.compile(r"(?<=[.!?])\s+")


def retrieve(question: str, lang: str, registry: list[Complex], k: int = TOP_K) -> list[tuple[float, Passage]]:
    """BM25 over the corpus; passages below MIN_SCORE are dropped, so off-topic questions retrieve nothing."""
    passages = corpus(lang, registry)
    docs = [Counter(_tokens(p.title + " " + p.text)) for p in passages]
    df = Counter(t for d in docs for t in d)
    avg = sum(sum(d.values()) for d in docs) / len(docs)
    query = set(_tokens(question)) - PLACE  # the city and region names occur everywhere and say nothing about the topic
    scored = []
    for passage, doc in zip(passages, docs):
        length = sum(doc.values())
        score = sum(log(1 + (len(docs) - df[t] + .5) / (df[t] + .5)) * doc[t] * (K1 + 1) / (doc[t] + K1 * (1 - B_LEN + B_LEN * length / avg)) for t in query if t in doc)
        if score >= MIN_SCORE:
            scored.append((score, passage))
    return sorted(scored, key=lambda s: -s[0])[:k]


PROMPTS = {
    "ru": ("Ты помощник сервиса проверки жилых комплексов Актау. Отвечай ТОЛЬКО по пронумерованным фрагментам ниже, 2-5 предложений, на русском. "
           "Можешь ставить номер фрагмента в квадратных скобках, например [2]. Не добавляй фактов, которых нет во фрагментах. "
           f"Не утверждай, что ЖК безопасен. Если ответа во фрагментах нет, ответь ровно: {NO_DATA}."),
    "kk": ("Сен Ақтау тұрғын үй кешендерін тексеру сервисінің көмекшісісің. Тек төмендегі нөмірленген үзінділер бойынша, 2-5 сөйлеммен, қазақша жауап бер. "
           "Үзінді нөмірін төртбұрышты жақшада қоюға болады, мысалы [2]. Үзінділерде жоқ дерек қоспа. "
           f"ТК қауіпсіз деп айтпа. Үзінділерде жауап болмаса, дәл былай жауап бер: {NO_DATA}."),
}


def verified_answer(raw: str, passages: list[Passage]) -> tuple[str, list[int]] | None:
    """The model's text if every sentence is grounded in the retrieved passages (most of its content words occur there).
    Returns the text without [n] marks and the 1-based indexes of the passages that support it, or None."""
    if NO_DATA in raw:
        return None
    if not {int(n) for n in REF.findall(raw)} <= set(range(1, len(passages) + 1)):
        return None
    clean = REF.sub("", raw).strip()
    sentences = [x for x in SENTENCE.split(clean) if _tokens(x)]
    if not sentences:
        return None
    union = set().union(*(_tokens(p.title + " " + p.text) for p in passages))
    for sentence in sentences:
        words = _tokens(sentence)
        if sum(w in union for w in words) / len(words) < GROUNDED_SHARE:
            return None
    answer_words = set(_tokens(clean))
    overlap = sorted(range(1, len(passages) + 1), key=lambda i: -len(answer_words & set(_tokens(passages[i - 1].title + " " + passages[i - 1].text))))
    return clean, overlap[:2]


def answer(question: str, lang: str, registry: list[Complex], llm: LlmConfig | None) -> dict:
    hits = retrieve(question, lang, registry)
    if not hits:
        return {"found": False, "blocks": [], "engine": "none"}
    passages = [p for _, p in hits]
    text, engine = None, "retrieval"
    if llm and llm.api_key:
        numbered = "\n".join(f"[{i}] {p.title}. {p.text}" for i, p in enumerate(passages, 1))
        try:
            raw = chat(llm, [{"role": "system", "content": PROMPTS[lang]}, {"role": "user", "content": f"Фрагменты:\n{numbered}\n\nВопрос: {question}"}], retries=1)
            checked = verified_answer(raw, passages)
            text, support = checked if checked else (None, [])
            engine = "llm" if text else "retrieval"
        except LlmUnavailable:
            text = None
    if text:
        blocks = [{"type": "text", "text": text}, {"type": "sources", "items": [{"label": passages[i - 1].title, "url": passages[i - 1].url} for i in support]}]
    else:
        blocks = [{"type": "heading", "text": passages[0].title}, {"type": "text", "text": passages[0].text},
                  {"type": "sources", "items": [{"label": p.title, "url": p.url} for p in passages[:3]]}]
    return {"found": True, "blocks": blocks, "engine": engine}
