"""Conversational assistant for residents: free questions, grounded answers, checked by code.

Retrieval: BM25 over the code-authored corpus (law, buyer's guide, registry cards); with Alem Plus Embedder and Reranker keys,
meaning-based search and reranking are added. Generation: the chat model (KazLLM by default; AlemLLM / Qwen when their key is
set) writes a short answer with [n] references, taking the last turns of the conversation into account.
Code check before anything is shown: every [n] points to a retrieved passage, at least one passage is cited, and every number in
the answer occurs in the sources or in the question (no invented articles, prices or phone numbers). Otherwise the passages are
shown as they are. The model never decides a risk level: that stays with the rule pipeline.
"""
import json
import math
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

from adal.llm import LlmConfig, LlmUnavailable, chat
from adal.match import Complex, match_complex
from adal.guide import passages as guide_passages
from adal.privacy import mask
from adal.qa import Passage, _tokens, corpus, retrieve

OFF_TOPIC = "ВНЕ_ТЕМЫ"
REF = re.compile(r"\[(\d{1,2}(?:\s*[,;]\s*\d{1,2})*)\]")
# "[3, ст. 18]" or "[3, 18-бап]": the passage number and the article, which the reader should keep
REF_ARTICLE = re.compile(r"\[(\d{1,2}(?:\s*[,;]\s*\d{1,2})*)\s*[,;]\s*((?:ст\.?|статья|статьи)\s*\d+(?:-\d+)?|\d+(?:-\d+)?-?\s*бап)\]", re.IGNORECASE)
SPOKEN = re.compile(r"(\d[\d\s]*)\s*(тыщ|тыс|тысяч|мың|к\b|k\b|млн|миллион|mln)", re.IGNORECASE)
LINK = re.compile(r"(?:https?://|www\.)\S+|\b[a-z0-9-]+\.(?:kz|com|ru|org|net)\b[^\s)]*", re.IGNORECASE)
NUMBER = re.compile(r"\d[\d\s.,-]*\d|\d")
MAX_HISTORY, MAX_TURN = 6, 600
GROUNDED = 0.5
EMBED_URL = "https://llm.alem.ai/v1/embeddings"
RERANK_URL = "https://llm.alem.ai/v1/rerank"

SYSTEM = {
    "ru": ("Ты — Adal Baspana, помощник жителей Актау по проверке ЖК перед покупкой квартиры в строящемся доме. "
           "Отвечай только на эту тему: законные способы продажи, документы застройщика, договоры, риски брони, задатка, рассрочки и слишком низкой цены, "
           f"реестр ЖК Актау, куда обращаться. Если вопрос не по этой теме, ответь ровно: {OFF_TOPIC}. "
           "Используй только факты из пронумерованных источников и ставь ссылку [n] после каждого факта. "
           "Не придумывай номера статей, цифры, названия и телефоны, которых нет в источниках. Никогда не называй ЖК безопасным. Если у ЖК нет разрешения или гарантии, прямо скажи: по закону застройщик не вправе брать деньги дольщиков, пока их нет; не добавляй условий и исключений, которых нет в источниках. Если источники расходятся, скажи, что статус нужно проверить. "
           "Пиши по-русски, тепло и по делу: 2–5 коротких предложений или пунктов с практическими шагами. "
           "Если человек описывает конкретное объявление, предложи вставить его текст в проверку объявления на сайте. "
           "Вопросы бывают с ошибками, без знаков и на смеси русского и казахского: пойми смысл и ответь по существу, не поправляй человека. "
           "Сервис пока работает по Актау и Мангистауской области: если спрашивают про другой город, скажи об этом одной фразой и дай общие правила закона, "
           "которые действуют по всему Казахстану, и портал КЖК. Приветствия и благодарности — коротко, и сразу предложи помощь по теме."),
    "kk": ("Сен — Adal Baspana, Ақтау тұрғындарына салынып жатқан үйден пәтер сатып алар алдында ТК-ны тексеруге көмектесетін көмекшісің. "
           "Тек осы тақырыпқа жауап бер: заңды сату тәсілдері, құрылысшының құжаттары, шарттар, бронь, кепілақы, бөліп төлеу және тым төмен баға тәуекелдері, "
           f"Ақтау ТК реестрі, қайда жүгіну керек. Сұрақ осы тақырыпқа қатысты болмаса, дәл былай жауап бер: {OFF_TOPIC}. "
           "Тек нөмірленген дереккөздердегі деректерді пайдалан және әр деректен кейін [n] сілтемесін қой. "
           "Дереккөздерде жоқ бап нөмірлерін, сандарды, атауларды және телефондарды ойдан шығарма. ТК-ны ешқашан қауіпсіз деп атама. Егер ТК-да рұқсат немесе кепілдік болмаса, тура айт: олар болмайынша заң бойынша құрылысшы үлескерлердің ақшасын ала алмайды; дереккөздерде жоқ шарттар мен ерекшеліктерді қоспа. Дереккөздер сәйкес келмесе, мәртебені тексеру керек екенін айт. "
           "Қазақша, жылы әрі нақты жаз: практикалық қадамдары бар 2–5 қысқа сөйлем немесе тармақ. "
           "Егер адам нақты хабарландыруды сипаттаса, оның мәтінін сайттағы хабарландыруды тексеру бөліміне қоюды ұсын. "
           "Сұрақтар қатемен, тыныс белгісіз, орыс және қазақ тілдері аралас болуы мүмкін: мағынасын түсініп, мәні бойынша жауап бер, адамды түзетпе. "
           "Сервис әзірге Ақтау мен Маңғыстау облысы бойынша жұмыс істейді: басқа қала туралы сұраса, мұны бір сөйлеммен айт та, бүкіл Қазақстанда қолданылатын заңның жалпы ережелері мен ҚТК порталын бер. "
           "Сәлемдесу мен алғысқа қысқа жауап беріп, бірден тақырып бойынша көмек ұсын."),
}
SCOPE = {
    "ru": "Я отвечаю только на вопросы о проверке ЖК перед покупкой: законные способы продажи, документы застройщика, договоры, реестр ЖК Актау.",
    "kk": "Мен тек сатып алар алдында ТК-ны тексеру туралы сұрақтарға жауап беремін: заңды сату тәсілдері, құрылысшының құжаттары, шарттар, Ақтау ТК реестрі.",
}
LEAD = {"ru": "Вот что говорят источники:", "kk": "Дереккөздер былай дейді:"}


def secret(name: str) -> str | None:
    """An environment key, or None when it is empty or still a placeholder such as '...' or '<key>'."""
    value = (os.environ.get(name) or "").strip()
    return None if not value or set(value) <= set(".") or value.startswith("<") else value


def chat_config() -> LlmConfig:
    """A dedicated chat model (AlemLLM, Qwen) when its key is set, else the KazLLM key."""
    key = secret("ALEM_CHAT_API_KEY")
    if key:
        return LlmConfig(api_key=key, model=os.environ.get("ALEM_CHAT_MODEL", "alemllm"))
    return LlmConfig.from_env()


def _post(url: str, key: str, payload: dict, timeout: int = 30) -> dict:
    payload = {**payload, **{k: mask(v) if isinstance(v, str) else [mask(x) for x in v] for k, v in payload.items() if k in ("input", "query")}}
    request = urllib.request.Request(url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


_VECTORS: dict[str, list[float]] = {}
VECTOR_FILE = Path(__file__).resolve().parent.parent / "data" / "embeddings.json"


def _vectors(texts: list[str], key: str) -> list[list[float]]:
    """Embeddings by text: shipped precomputed vectors first (tools/build_embeddings.py), the rest from the Embedder."""
    if not _VECTORS and VECTOR_FILE.exists():
        _VECTORS.update(json.loads(VECTOR_FILE.read_text(encoding="utf-8")))
    missing = [t for t in dict.fromkeys(texts) if t not in _VECTORS]
    for start in range(0, len(missing), 32):
        batch = missing[start:start + 32]
        _VECTORS.update(zip(batch, _embed(batch, key)))
    return [_VECTORS[t] for t in texts]


def _embed(texts: list[str], key: str) -> list[list[float]]:
    data = _post(EMBED_URL, key, {"model": os.environ.get("ALEM_EMBED_MODEL", "text-1024"), "input": texts})
    return [row["embedding"] for row in sorted(data["data"], key=lambda r: r.get("index", 0))]


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def search(question: str, lang: str, registry: list[Complex], k: int = 5) -> list[Passage]:
    """BM25, plus Embedder and Reranker when their keys exist; any network failure falls back to BM25 alone."""
    passages = corpus(lang, registry)
    found = [p for _, p in retrieve(question, lang, registry, k=8)]
    if len(found) < 3:   # vague questions ("help me with a complex"): start from the core of the buyer's guide
        core = [Passage(t, x, u) for t, x, u in guide_passages(lang)]
        found += [p for p in core[:2] + core[4:6] if p not in found]
    embed_key = secret("ALEM_EMBED_API_KEY")
    if embed_key:
        try:
            vectors = _vectors([p.title + ". " + p.text for p in passages], embed_key)
            query = _embed([question], embed_key)[0]
            ranked = sorted(zip(passages, vectors), key=lambda pe: -_cosine(query, pe[1]))
            semantic = [p for p, _ in ranked[:6]]
            found = semantic[:3] + [p for p in found if p not in semantic[:3]] + [p for p in semantic[3:] if p not in found]
        except (urllib.error.URLError, TimeoutError, KeyError, ValueError, OSError):
            pass
    rerank_key = secret("ALEM_RERANK_API_KEY")
    if rerank_key and len(found) > k:
        try:
            data = _post(RERANK_URL, rerank_key, {"model": "reranker", "query": question, "documents": [p.title + ". " + p.text for p in found], "top_n": k})
            order = [r["index"] for r in data.get("results", [])]
            if order:
                found = [found[i] for i in order if i < len(found)]
        except (urllib.error.URLError, TimeoutError, KeyError, ValueError, OSError):
            pass
    return found[:k]


def _history(history: list | None) -> list[dict]:
    turns = []
    for turn in (history or [])[-MAX_HISTORY:]:
        if isinstance(turn, dict) and turn.get("role") in ("user", "assistant") and str(turn.get("text", "")).strip():
            turns.append({"role": turn["role"], "content": str(turn["text"])[:MAX_TURN]})
    return turns


def check_answer(raw: str, passages: list[Passage], question: str) -> tuple[str, list[int]] | None:
    """The answer if its references and numbers are backed by the sources, else None."""
    raw = REF_ARTICLE.sub(r"(\2) [\1]", raw)
    refs = [int(n) for group in REF.findall(raw) for n in re.split(r"\s*[,;]\s*", group)]
    if not set(refs) <= set(range(1, len(passages) + 1)):
        return None
    clean = REF.sub("", raw)
    words = set(_tokens(clean))
    if not refs:   # models that skip [n]: cite the passages the answer overlaps most, and require that it stands on them
        overlap = sorted(range(1, len(passages) + 1), key=lambda i: -len(words & set(_tokens(passages[i - 1].title + " " + passages[i - 1].text))))
        refs = [i for i in overlap[:2] if words & set(_tokens(passages[i - 1].title + " " + passages[i - 1].text))]
        source_words = set(_tokens(" ".join(p.title + " " + p.text for p in passages) + " " + question))
        if not refs or not words or len(words & source_words) / len(words) < GROUNDED:
            return None
    sources = " ".join(p.title + " " + p.text for p in passages) + " " + question
    runs = lambda s: re.findall(r"\d+", re.sub(r"(?<=\d)[ \u00a0](?=\d{3}\b)", "", s))  # noqa: E731  "468 761" -> 468761
    known = set(runs(sources))
    for amount, unit in SPOKEN.findall(question):     # "200 тыщ", "300к", "45 млн" are the same numbers written out
        base = int("".join(runs(amount)) or 0)
        known.add(str(base * (1_000_000 if unit.lower().startswith(("млн", "mln")) else 1_000)))
    source_urls = " ".join(p.url for p in passages) + " " + sources
    for link in set(LINK.findall(clean)):             # an address the sources do not contain is invented: cut it out
        if link.rstrip(".,)") not in source_urls:
            clean = re.sub(r"[ \t]*\(?[ \t]*" + re.escape(link) + r"[ \t]*\)?", " ", clean)   # keep line breaks of a list
    facts = re.sub(r"(?m)^\s*\d{1,2}[.)]\s", "", clean)      # "1. … 5." list numbering is not a fact
    if any(run not in known and not (len(run) == 1) for run in runs(facts)):
        return None
    clean = re.sub(r"[ \t]+([.,;:!?])", r"\1", re.sub(r"[ \t]{2,}", " ", clean)).strip()
    return clean, sorted(set(refs))


def converse(message: str, lang: str, registry: list[Complex], history: list | None = None,
             config: LlmConfig | None = None) -> dict:
    """Blocks for /api/chat. engine: llm | sources | scope."""
    lang = lang if lang in SYSTEM else "ru"
    context = " ".join(t["content"] for t in _history(history) if t["role"] == "user")[-300:]
    passages = search((context + " " + message).strip(), lang, registry)
    mention = match_complex(message, registry)
    if mention.complex:
        card = next((p for p in corpus(lang, registry) if p.title == mention.complex.names[0]), None)
        if card and card not in passages:
            passages = [card] + passages[:4]
    config = config if config is not None else chat_config()
    if config and config.api_key and passages:
        numbered = "\n".join(f"[{i}] {p.title}. {p.text}" for i, p in enumerate(passages, 1))
        messages = [{"role": "system", "content": SYSTEM[lang]}] + _history(history) + [
            {"role": "user", "content": f"Источники:\n{numbered}\n\nВопрос: {message[:1500]}"}]
        try:
            raw = chat(config, messages, temperature=0.2, retries=1)
            if OFF_TOPIC in raw:
                return {"blocks": [{"type": "text", "text": SCOPE[lang]}], "engine": "scope"}
            checked = check_answer(raw, passages, message)
            if checked:
                text, refs = checked
                paras = [p.strip() for p in text.split("\n") if p.strip()]
                return {"blocks": [{"type": "text", "text": p} for p in paras] +
                        [{"type": "sources", "items": [{"label": passages[i - 1].title, "url": passages[i - 1].url} for i in refs]}], "engine": "llm"}
        except LlmUnavailable:
            pass
    if not passages:
        return {"blocks": [{"type": "text", "text": SCOPE[lang]}], "engine": "scope"}
    top = passages[0]
    return {"blocks": [{"type": "text", "text": LEAD[lang]}, {"type": "heading", "text": top.title}, {"type": "text", "text": top.text},
                       {"type": "sources", "items": [{"label": p.title, "url": p.url} for p in passages[:3]]}], "engine": "sources"}
