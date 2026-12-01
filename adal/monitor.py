"""Live monitoring of public sources for the specialist.

Reads only public pages (robots.txt respected, one request per second, honest User-Agent),
turns each page into text, checks it with the same pipeline as the buyer page and writes
data/feed.json. Closed platforms (Krisha.kz, OLX, WhatsApp, Instagram feeds) are never fetched.
"""
import html as htmllib
import json
import re
import threading
import time
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path

from adal.match import load_registry
from adal.privacy import mask
from adal.pipeline import check, public_prediction

ROOT = Path(__file__).resolve().parent.parent
from adal import state

FEED_PATH = state.path("feed.json")
SOCIAL_PATH = ROOT / "data" / "social_sources.json"
INSTAGRAM_PATH = ROOT / "data" / "instagram_posts.json"
UA = "AdalBaspana-monitor/0.1 (hackathon research; public pages only)"
DELAY_S = 1.0
KORTER = "https://korter.kz"
KORTER_LIST = KORTER + "/" + urllib.parse.quote("новостройки-актау")
TG_CHANNEL = "https://t.me/s/mangystau_news"
OFFICIAL_KEYWORDS = re.compile(r"дольщик|долев|жило\w+ комплекс|\bЖК\b|разрешени\w+ на привлечен|тұрғын үй кешен|үлескер", re.IGNORECASE)

_robots: dict[str, urllib.robotparser.RobotFileParser] = {}


class FetchError(Exception):
    pass


def _allowed(url: str) -> bool:
    parts = urllib.parse.urlsplit(url)
    base = f"{parts.scheme}://{parts.netloc}"
    if base not in _robots:
        parser = urllib.robotparser.RobotFileParser(base + "/robots.txt")
        try:
            parser.read()
        except OSError:
            parser = None
        _robots[base] = parser
    parser = _robots[base]
    return True if parser is None else parser.can_fetch(UA, url)


def fetch(url: str, timeout: int = 25) -> str:
    if not _allowed(url):
        raise FetchError(f"robots.txt disallows {url}")
    request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ru,kk;q=0.8"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8", errors="replace")
    except OSError as error:
        raise FetchError(f"{type(error).__name__}: {url}") from error


def html_to_text(raw: str) -> str:
    raw = re.sub(r"<(script|style|noscript)\b.*?</\1>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"<(br|/p|/div|/li|/h\d|/tr|/section)\b[^>]*>", "\n", raw, flags=re.I)
    text = htmllib.unescape(re.sub(r"<[^>]+>", " ", raw))
    lines = (re.sub(r"[ \t ]+", " ", line).strip() for line in text.splitlines())
    return "\n".join(line for line in lines if line)


def _meta(raw: str, prop: str) -> str:
    match = re.search(rf'<meta[^>]+(?:property|name)="{prop}"[^>]+content="([^"]*)"', raw) or re.search(
        rf'<meta[^>]+content="([^"]*)"[^>]+(?:property|name)="{prop}"', raw)
    return htmllib.unescape(match.group(1)) if match else ""


def complex_links(list_html: str) -> list[str]:
    found = re.findall(r'href="(/(?:%D0%B6%D0%BA|жк)-[^"#?]*)"', list_html)
    return sorted({KORTER + urllib.parse.quote(link, safe="/%-") for link in found})


def watchlist_links(registry) -> list[str]:
    """Korter page guesses for every registry complex (Latin spelling); missing pages are skipped quietly."""
    urls = []
    for item in registry:
        for name in item.names:
            slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
            if slug and re.search(r"[a-z]", name.lower()):
                urls.append(KORTER + "/" + urllib.parse.quote(f"жк-{slug}-актау", safe="-"))
                break
    return urls


def parse_complex_page(raw: str, url: str) -> dict | None:
    """Korter complex page -> compact record, or None when it is not a complex page."""
    text = html_to_text(raw)
    title_match = re.search(r"<h1[^>]*>(.*?)</h1>", raw, re.S)
    if not title_match:
        return None
    title = html_to_text(title_match.group(1)).replace("\n", " ")
    lines = text.splitlines()
    developer = ""
    for index, line in enumerate(lines):
        if line == "Застройщик" and index + 1 < len(lines):
            developer = lines[index + 1]
            break
    houses = re.findall(r"(\d+)\s+дом\w*\s+(строятся|строится|сдано|построено)", text)
    built = sum(int(n) for n, word in houses if word in ("сдано", "построено"))
    building = sum(int(n) for n, word in houses if word.startswith("строит"))
    building = max(building, sum(1 for line in lines if line.lower() == "строится"))
    built = max(built, sum(1 for line in lines if line.lower() in ("сдан", "сдано", "построено")))
    if re.search(r"Дом \d+\s*[–-]\s*построено", text):
        built = max(built, len(re.findall(r"Дом \d+\s*[–-]\s*построено", text)))
    installment = "Рассрочка" in text and "Доступно" in text
    disclaimer = "с целью изучения спроса" in text or "с целью определения спроса" in text
    address = next((line for line in lines[:40] if "мкрн" in line or "микрорайон" in line), "")
    about = ""
    if "О жилом комплексе" in lines:
        start = lines.index("О жилом комплексе") + 1
        about = " ".join(lines[start:start + 6])[:700]
    parts = [f"{title}", f"Застройщик: {developer}" if developer else "", address,
             f"Домов строится: {building}, сдано: {built}" if houses else ""]
    if installment:
        parts.append("Застройщик сообщил, что в этом ЖК можно купить жилье в рассрочку.")
    parts.append(about)
    return {"title": title, "developer": developer, "address": address, "built": built, "building": building,
            "installment": installment, "disclaimer": disclaimer, "image": _meta(raw, "og:image"),
            "text": "\n".join(p for p in parts if p), "url": url}


def parse_channel(raw: str) -> list[dict]:
    posts = []
    for post_id, body, stamp in re.findall(
            r'data-post="([^"]+)".*?<div class="tgme_widget_message_text[^>]*>(.*?)</div>.*?<time[^>]*datetime="([^"]+)"', raw, re.S):
        text = html_to_text(body)
        if OFFICIAL_KEYWORDS.search(text):
            posts.append({"id": post_id, "text": text, "published_at": stamp[:10], "url": f"https://t.me/{post_id}"})
    return posts


def _priority(prediction: dict, record: dict) -> str:
    if prediction["risk"] == "red":
        return "high"
    if prediction["match_status"] == "not_found" and record["building"] and (record["installment"] or record["disclaimer"]):
        return "high"
    unknown_stage = not record["building"] and not record["built"]
    if prediction["risk"] == "yellow" or (prediction["match_status"] == "not_found" and (record["building"] or (unknown_stage and record["installment"]))):
        return "medium"
    return "low"


class Scan:
    """One monitoring run; progress is readable from another thread."""

    def __init__(self) -> None:
        self.running = False
        self.log: list[str] = []
        self.done = 0
        self.total = 0
        self._lock = threading.Lock()

    def say(self, message: str) -> None:
        with self._lock:
            self.log.append(message)
            self.log = self.log[-60:]

    def state(self) -> dict:
        with self._lock:
            return {"running": self.running, "done": self.done, "total": self.total, "log": list(self.log)}

    def run(self, max_complexes: int = 40, pages: int = 14, deadline: float | None = None) -> None:
        """Full scan; with a deadline (serverless request limit) it stops in time and keeps the rest of the previous feed."""
        self.running, self.done, self.total, self.log = True, 0, 0, []
        registry = load_registry()
        items: list[dict] = []
        sources: dict[str, int] = {"catalog": 0, "tg_posts": 0}
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        partial = False

        def late() -> bool:
            nonlocal partial
            if deadline is not None and time.time() > deadline:
                if not partial:
                    self.say("Время запроса вышло: остальное обновится при следующем запуске")
                partial = True
            return partial
        try:
            self.say("Читаю список новостроек Актау на korter.kz")
            links = complex_links(fetch(KORTER_LIST))[:max_complexes]
            for slug_url in watchlist_links(registry):
                if slug_url not in links:
                    links.append(slug_url)
            self.total = len(links) + pages
            self.say(f"Найдено ЖК в каталоге: {len(links)}")
            for link in links:
                if late():
                    break
                time.sleep(DELAY_S)
                try:
                    record = parse_complex_page(fetch(link), link)
                except FetchError:
                    record = None
                self.done += 1
                if not record:
                    continue
                sources["catalog"] += 1
                record["text"] = mask(record["text"])
                prediction = public_prediction(check(record["text"], listing_id=link.rsplit("/", 1)[-1], registry=registry))
                priority = _priority(prediction, record)
                self.say(f"{record['title']}: {prediction['risk']} · приоритет {priority}")
                items.append({"id": "k:" + link, "kind": "catalog", "source": "Korter", "url": urllib.parse.unquote(link),
                              "title": record["title"], "image": record["image"], "developer": record["developer"],
                              "address": record["address"], "built": record["built"], "building": record["building"],
                              "fetched_at": now, "text": record["text"], "prediction": prediction, "priority": priority})
            before = None
            for _ in range(pages):
                if late():
                    break
                time.sleep(DELAY_S)
                url = TG_CHANNEL + (f"?before={before}" if before else "")
                self.say("Читаю официальный канал Центра общественных коммуникаций Мангистау")
                try:
                    raw = fetch(url)
                except FetchError as error:
                    self.say(f"Пропуск: {error}")
                    self.done += 1
                    break
                ids = [int(i) for i in re.findall(r'data-post="[^/"]+/(\d+)"', raw)]
                sources["tg_posts"] += len(ids)
                for post in parse_channel(raw):
                    post["text"] = mask(post["text"])
                    items.append({"id": "t:" + post["id"], "kind": "official", "source": "Telegram · Мангистау", "url": post["url"],
                                  "title": post["text"][:120], "text": post["text"], "published_at": post["published_at"],
                                  "fetched_at": now, "priority": "info"})
                self.done += 1
                before = min(ids) if ids else None
                if before is None:
                    break
            items += social_items(registry, now)
            items += graph_items(registry, now, self.say)
            if partial:   # what this short run did not reach stays from the previous scan
                fresh = {item["id"] for item in items}
                items += [old for old in load_feed().get("items", []) if old.get("id") not in fresh]
            order = {"high": 0, "medium": 1, "info": 2, "low": 3}
            items.sort(key=lambda item: (order.get(item["priority"], 9), item.get("title", "")))
            FEED_PATH.write_text(json.dumps({"scanned_at": now, "sources": sources, "items": items}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            self.say(f"Готово: {len(items)} записей в ленте")
        finally:
            self.running = False


def social_items(registry, now: str) -> list[dict]:
    """Hand-collected public Instagram posts (see data/social_sources.json), checked by the same pipeline."""
    if not SOCIAL_PATH.exists():
        return []
    out = []
    for row in json.loads(SOCIAL_PATH.read_text(encoding="utf-8")):
        prediction = public_prediction(check(row["text"], listing_id=row["listing_id"], published_at=row.get("published_at"), registry=registry))
        priority = "high" if prediction["risk"] == "red" else "medium" if prediction["risk"] == "yellow" else "low"
        out.append({"id": "s:" + row["listing_id"], "kind": "social", "source": "Instagram", "url": row.get("source_url", ""),
                    "title": (row["text"].splitlines() or [""])[0][:110], "text": row["text"], "published_at": row.get("published_at"),
                    "fetched_at": now, "account": row.get("account", ""), "prediction": prediction, "priority": priority})
    if INSTAGRAM_PATH.exists():
        for row in json.loads(INSTAGRAM_PATH.read_text(encoding="utf-8")):
            prediction = public_prediction(check(row["text"], listing_id=row["id"], published_at=row.get("published_at"), registry=registry))
            priority = "high" if prediction["risk"] == "red" else "medium" if prediction["risk"] == "yellow" else "low"
            out.append({"id": "s:" + row["id"], "kind": "social", "source": "Instagram", "url": row["url"], "title": row["text"][:110],
                        "text": row["text"], "published_at": row.get("published_at"), "fetched_at": now, "account": row.get("account", ""),
                        "truncated": True, "prediction": prediction, "priority": priority})
    return out


def graph_items(registry, now: str, say=lambda message: None) -> list[dict]:
    """Official Instagram Graph API (Business Discovery); runs only when IG_ACCESS_TOKEN and IG_USER_ID are set."""
    from adal.instagram import GraphConfig, accounts, fetch_posts
    config = GraphConfig.from_env()
    if not config:
        return []
    out = []
    for handle in accounts():
        try:
            posts = fetch_posts(handle, config)
        except (OSError, ValueError) as error:
            say(f"Instagram API, @{handle}: {type(error).__name__}")
            continue
        for post in posts:
            prediction = public_prediction(check(post["text"], listing_id=post["id"], published_at=post["published_at"], registry=registry))
            priority = "high" if prediction["risk"] == "red" else "medium" if prediction["risk"] == "yellow" else "low"
            out.append({"id": "g:" + post["id"], "kind": "social", "source": "Instagram API", "url": post["url"], "title": post["text"][:110],
                        "text": post["text"], "published_at": post["published_at"], "fetched_at": now, "account": post["account"],
                        "image": post["image"], "prediction": prediction, "priority": priority})
        say(f"Instagram API, @{handle}: {len(posts)} постов")
    return out


def load_feed() -> dict:
    if FEED_PATH.exists():
        return json.loads(FEED_PATH.read_text(encoding="utf-8"))
    return {"scanned_at": None, "items": []}
