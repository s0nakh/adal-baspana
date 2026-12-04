"""Web app: `python -m adal.web` -> http://127.0.0.1:8000 (stdlib only).

Public: site, registry, visitor chat. Specialist only (X-Token from the access code): feed, scan, exports, briefing.
"""
import hashlib
import html
import hmac
import json
import os
import re
import secrets
import threading
import time
import urllib.parse
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from adal.chat import respond
from adal.dedupe import find_same, fold_signals
from adal.images import load_images
from adal.llm import LlmConfig
from adal.match import load_registry
from adal.monitor import Scan, load_feed
from datetime import datetime, timedelta, timezone

from adal import audit, hfsync, state
from adal.promises import load_map, view as promises_view
from adal.renders import from_data_url, load_library as load_renders
from adal.act_satellite import load_plots, plot_hashes, summary as satellite_summary, with_satellite
from adal.act import UnsignedActError, build as build_act, fingerprint, manifest, verify_page as verify_act_page
from adal.pqsign import SigningKeyError, published_key, sign_if_configured
from adal.solana import anchor as anchor_hash
from adal.ad_law import applies, check_ad
from adal.pipeline import check, public_prediction
from adal.predict import load_env
from adal.upload import parse_jsonl
from adal import ocr, stt
from adal.guide import guide
from adal import telegram_bot
from adal.privacy import mask
from adal.registry_edit import EditError, import_registry, notice_drafts, restore_backup, save as save_registry
from adal.reports import briefing, briefing_html, briefing_markdown, export_json, problem_complexes, workbook
from adal.xlsx import build_xlsx

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "web" / "index.html"
SPECIALIST_PAGE = ROOT / "web" / "specialist.html"
ASSETS = ROOT / "web" / "assets"
ASSET_TYPES = {".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg"}
MAX_BODY = 200_000
MAX_TEXT = 20_000           # a pasted advertisement is never longer; the rest is cut, not refused
REGISTRY = load_registry()
SCAN = Scan()
SESSION_IDLE_S = 30 * 60
SESSION_SECRET = (os.environ.get("SESSION_SECRET") or secrets.token_hex(32)).encode()
REVOKED: set[str] = set()
SERVERLESS = os.environ.get("ADAL_SERVERLESS") == "1"
SERVERLESS_SCAN_S = 16          # Netlify proxy and Vercel (30 s, vercel.json) both wait less than the limit; the scan stops well before
SERVERLESS_COMPLEXES = 6
SERVERLESS_PAGES = 2


def _sign(payload: str) -> str:
    return hmac.new(SESSION_SECRET, payload.encode(), "sha256").hexdigest()[:32]


def new_session(sid: str | None = None) -> str:
    """A signed token (session id + expiry): valid on any server instance that shares SESSION_SECRET, no server memory needed."""
    payload = f"{sid or secrets.token_urlsafe(12)}.{int(time.time()) + SESSION_IDLE_S}"
    return f"{payload}.{_sign(payload)}"


def _parse(token: str) -> tuple[str, int] | None:
    try:
        sid, exp, sig = token.rsplit(".", 2)
        return (sid, int(exp)) if hmac.compare_digest(sig, _sign(f"{sid}.{exp}")) else None
    except ValueError:
        return None


def session_ok(token: str) -> bool:
    parsed = _parse(token) if token else None
    return bool(parsed) and parsed[1] > time.time() and parsed[0] not in REVOKED


def end_session(token: str) -> bool:
    parsed = _parse(token) if token else None
    if parsed:
        REVOKED.add(parsed[0])
    return bool(parsed)


PIN = ""
UPLOADS: list[dict] = []
UPLOADS_FILE = state.path("uploads.json")
MAX_UPLOAD = 2_000_000
DEFAULT_PIN = "123"
_attempts: list[float] = []
MAX_ATTEMPTS_PER_MIN = 6
LOCKED_GET = ("/api/audit", "/api/act", "/api/dashboard", "/api/scan/status", "/api/export/xlsx", "/api/export/json", "/api/report")


UPLOAD_RETENTION_DAYS = 30


def _fresh_uploads(items: list[dict]) -> list[dict]:
    """Uploaded ads are kept for 30 days, then dropped: the service keeps no more than the work needs."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=UPLOAD_RETENTION_DAYS)).isoformat(timespec="seconds")
    return [item for item in items if str(item.get("fetched_at") or "") >= cutoff]


def _real_date(day: str) -> bool:
    try:
        datetime.strptime(day, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def save_uploads() -> None:
    UPLOADS[:] = _fresh_uploads(UPLOADS)
    try:
        UPLOADS_FILE.write_text(json.dumps(UPLOADS, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def reload_state() -> None:
    """Re-read everything that lives in the state folder (after it was refreshed from the store)."""
    REGISTRY[:] = load_registry()
    audit.reset()
    try:
        UPLOADS[:] = _fresh_uploads(json.loads(UPLOADS_FILE.read_text(encoding="utf-8")) if UPLOADS_FILE.exists() else [])
    except ValueError:
        UPLOADS[:] = []


def _pin_ok(candidate: str) -> bool:
    now = time.time()
    _attempts[:] = [t for t in _attempts if now - t < 60]
    if len(_attempts) >= MAX_ATTEMPTS_PER_MIN:
        return False
    _attempts.append(now)
    return hmac.compare_digest(candidate.encode(), PIN.encode())


SIGNALS_PER_HOUR = 30
DUPLICATE_WINDOW_S = 24 * 3600        # the same ad again within a day is not taken
_signal_times: list[float] = []
SIGNAL_SOURCE = {"telegram": "🚩 Сигнал жителя · Telegram", "site": "🚩 Сигнал жителя · сайт"}


def add_signal(text: str, channel: str) -> "bool | str":
    """A resident's anonymous report: the depersonalised ad goes to the specialist's feed (no name, chat or phone).
    True: new report; "duplicate": the same ad (by a fingerprint of its depersonalised text) was already reported; False: refused."""
    now = time.time()
    _signal_times[:] = [t for t in _signal_times if now - t < 3600]
    text = mask(str(text or "").strip())[:MAX_TEXT]
    if len(text) < 10 or len(_signal_times) >= SIGNALS_PER_HOUR:
        return False
    key = "s-" + hashlib.sha256(text.encode()).hexdigest()[:12]
    existing = (next((i for i in UPLOADS if i.get("id") == "u:" + key), None)
                or find_same(text, [i for i in UPLOADS if i.get("kind") == "signal"]))   # the same ad as a screenshot or retyped
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if existing is not None:
        reported = datetime.fromisoformat(str(existing.get("fetched_at") or stamp))
        counted = {**existing, "reports": (existing.get("reports") or 1) + 1}
        if (datetime.now(timezone.utc) - reported).total_seconds() < DUPLICATE_WINDOW_S:
            UPLOADS[:] = [counted if i is existing else i for i in UPLOADS]
            save_uploads()
            return "duplicate"                       # the same ad within a day: counted on the record, no copy, no second notice
        _signal_times.append(now)                    # a day later it is news again: the record moves up and the specialist is told
        updated = {**counted, "fetched_at": stamp, "priority": "high"}
        UPLOADS[:] = [updated] + [i for i in UPLOADS if i is not existing]
        save_uploads()
        audit.log("signal", {"channel": channel, "risk": updated["prediction"]["risk"], "again": True, "record": updated["id"]}, actor="resident")
        _notify_signal(updated, channel)
        return True
    _signal_times.append(now)
    items, _ = parse_jsonl(json.dumps({"listing_id": key, "text": text}, ensure_ascii=False), REGISTRY,
                           now=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    if not items:
        return False
    prediction = items[0]["prediction"]
    name = next((c.names[0] for c in REGISTRY if c.complex_id == prediction.get("complex_id")), "")
    quote = next((e["quote"] for e in prediction.get("evidence", []) if e.get("type") == "text" and e.get("quote")), "")
    in_feed = find_same(text, load_feed().get("items", []))      # the scanner already found this ad: the report goes on its row
    excerpt = quote or next((line.strip() for line in text.splitlines() if len(line.strip()) >= 12), text)[:80]
    item = {**items[0], "kind": "signal", "source": SIGNAL_SOURCE.get(channel, SIGNAL_SOURCE["site"]), "reports": 1,
            "complex_name": name, "quote": quote,
            "title": f"🚩 {name or 'ЖК не определён'} — «{excerpt[:80]}»",
            "priority": "high" if prediction["risk"] == "red" else "medium",
            **({"same_as": in_feed["id"]} if in_feed else {})}
    UPLOADS.insert(0, item)
    save_uploads()
    audit.log("signal", {"channel": channel, "risk": item["prediction"]["risk"], "record": item["id"]}, actor="resident")
    _notify_signal(item, channel)
    return True


def _notify_signal(item: dict, channel: str) -> None:
    """Tell every subscribed specialist; a failure to reach Telegram never loses the report itself."""
    bot_token = telegram_bot.token()
    if not bot_token:
        return
    prediction = item.get("prediction") or {}
    name = item.get("complex_name") or next((c.names[0] for c in REGISTRY if c.complex_id == prediction.get("complex_id")), "")
    quote = item.get("quote") or next((e["quote"] for e in prediction.get("evidence", []) if e.get("type") == "text" and e.get("quote")), "")
    risk = {"red": "🔴 высокий риск", "yellow": "🟡 есть риски"}.get(prediction.get("risk"), "⚪ проверить")
    link = f"{telegram_bot.SITE}/specialist#item={urllib.parse.quote(item.get('same_as') or item['id'])}"
    repeat = " · это объявление уже есть в ленте сканера" if item.get("same_as") else ""
    try:
        telegram_bot.notify_specialists(
            f"🚩 <b>Сигнал жителя</b> ({'через Telegram-бот' if channel == 'telegram' else 'с сайта'}), анонимно{repeat}\n\n"
            f"ЖК: <b>{html.escape(name or 'не определён')}</b> · {risk}\n"
            + (f"Цитата: «{html.escape(quote[:160])}»\n" if quote else "")
            + "\nЧто сделать: откройте запись, проверьте объявление; если подтвердилось — «Акт по записи» и письмо застройщику.\n"
            f"<a href=\"{link}\">Открыть запись в кабинете</a>", bot_token)
    except OSError:
        pass


def _with_photos(items: list[dict]) -> list[dict]:
    photos = load_images()
    for entry in items:
        cid = (entry.get("prediction") or {}).get("complex_id")
        if not entry.get("image") and cid in photos:
            entry["image"] = photos[cid]["image"]
    return items


EXAMPLE_ID = "AKT-R-017"


def example_listing() -> dict:
    """One real public Instagram post from our training set (phones already masked), for the 'try it' button."""
    path = Path(__file__).resolve().parent.parent / "data" / "listings_train.jsonl"
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["listing_id"] == EXAMPLE_ID:
            return {"text": row["text"], "id": EXAMPLE_ID}
    return {"text": ""}


QUEUE = state.path("unknown_queue.json")
QUEUE_LOCK = threading.Lock()
DIGITS = re.compile(r"\+?\d[\d\s()-]{4,}")


def note_unknown(mention: str) -> None:
    """Count a complex that residents asked about and the registry lacks: the specialist's queue for extending the registry.
    Only the short name is kept (digit runs such as phone numbers are dropped), never the advertisement text."""
    name = " ".join(DIGITS.sub("", mention).split())[:60]
    if len(name) < 3:
        return
    with QUEUE_LOCK:
        queue = json.loads(QUEUE.read_text(encoding="utf-8")) if QUEUE.exists() else {}
        row = queue.get(name.lower(), {"name": name, "count": 0})
        queue[name.lower()] = {**row, "count": row["count"] + 1, "last_seen": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        try:
            QUEUE.write_text(json.dumps(queue, ensure_ascii=False, indent=1), encoding="utf-8")
        except OSError:  # read-only file system (static mode): the queue is simply not kept
            pass


def unknown_queue() -> list[dict]:
    with QUEUE_LOCK:
        rows = list(json.loads(QUEUE.read_text(encoding="utf-8")).values()) if QUEUE.exists() else []
    return sorted(rows, key=lambda r: (-r["count"], r["name"]))[:20]


ANCHORS = state.path("anchors.jsonl")


def act_entries(wanted: str) -> list[dict]:
    return [i for i in load_feed().get("items", []) + UPLOADS if (i.get("id") == wanted if wanted else i.get("priority") == "high")]


SATELLITE = load_plots()
RENDERS = load_renders()
CITY_MAP = load_map()


def act_manifest(entries: list[dict]) -> str:
    return manifest([fingerprint(e.get("text", "")) for e in entries] + plot_hashes(entries, SATELLITE))


def _act_signer(root: str, content: str) -> dict | None:
    """ML-DSA signature of the act, or None. A broken key must not hide the act: it is issued unsigned and the log says why."""
    try:
        return sign_if_configured(root, content)
    except SigningKeyError as error:
        print(f"act signature skipped: {error}", flush=True)
        return None


def latest_anchor(root: str) -> dict | None:
    if not ANCHORS.exists():
        return None
    rows = [json.loads(line) for line in ANCHORS.read_text(encoding="utf-8").splitlines() if line.strip()]
    return next((r for r in reversed(rows) if r.get("manifest") == root), None)


def record_anchor(root: str, cluster: str) -> dict:
    existing = latest_anchor(root)
    if existing and existing.get("cluster") == cluster:
        return existing
    result = {**anchor_hash(root, cluster), "manifest": root, "anchored_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    with open(ANCHORS, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(result, ensure_ascii=False) + "\n")
    return result


def _with_ad23(items: list[dict]) -> list[dict]:
    """Per-item article 23 checklist, computed on the fly from the stored text (never stored, so the rule can evolve)."""
    return [{**entry, "ad23": check_ad(entry.get("text", ""), REGISTRY) if applies(entry.get("kind", ""), entry.get("text", "")) else None} for entry in items]


def _ad23_counts(items: list[dict]) -> dict:
    checked = [i["ad23"] for i in items if i.get("ad23")]
    missing = lambda key: sum(1 for c in checked if next(r for r in c if r["id"] == key)["state"] != "found")  # noqa: E731
    return {"checked": len(checked), "no_permit": missing("permit"), "no_developer": missing("developer")}


def dashboard() -> dict:
    feed = load_feed()
    items = _with_ad23(fold_signals(UPLOADS, _with_photos(feed.get("items", []))))
    problems = problem_complexes(REGISTRY, feed)
    return {"scanned_at": feed.get("scanned_at"), "sources": feed.get("sources", {}), "problems": problems, "items": items,
            "ad23": _ad23_counts(items), "satellite": {cid: {lang: satellite_summary(plot, lang) for lang in ("ru", "kk")} for cid, plot in SATELLITE.items()},
            "map": promises_view(CITY_MAP, REGISTRY, items, SATELLITE),
            "unknown_queue": unknown_queue(), "counts": {"registry": len(REGISTRY), "problem": len(problems), "items": len(items),
                       "high": sum(1 for i in items if i.get("priority") == "high"),
                       "medium": sum(1 for i in items if i.get("priority") == "medium")}}


class Handler(BaseHTTPRequestHandler):
    server_version = "AdalBaspana/0.2"

    def _send(self, status: int, body: bytes, content_type: str, extra: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        token = self.headers.get("X-Token", "") if self.headers else ""
        if token and session_ok(token):   # sliding session: every authorised answer carries a renewed token
            self.send_header("X-Token-Refresh", new_session(_parse(token)[0]))
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload, status: int = 200) -> None:
        self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _specialist(self) -> bool:
        return session_ok(self.headers.get("X-Token", ""))

    def do_GET(self) -> None:  # noqa: N802
        self._around(self._get)

    def do_POST(self) -> None:  # noqa: N802
        self._around(self._post)

    def _around(self, handler) -> None:
        """Fresh state before the request, durable state after it (no-op without a store). Any unexpected error becomes a
        clear JSON answer instead of a dropped connection."""
        if hfsync.stale():
            hfsync.pull()
            reload_state()
        try:
            handler()
        except Exception as error:  # noqa: BLE001  the last line of defence: log the type, answer politely
            print("request failed:", self.path.split("?", 1)[0], type(error).__name__)
            try:
                self._json({"error": "Не получилось обработать запрос. Проверьте данные и попробуйте ещё раз."}, 500)
            except OSError:
                pass
        finally:
            hfsync.push_changed()

    def _get(self) -> None:
        parts = urllib.parse.urlsplit(self.path)
        query = urllib.parse.parse_qs(parts.query)
        lang = query.get("lang", ["ru"])[0]
        lang = lang if lang in ("ru", "kk") else "ru"
        path = parts.path
        if path == "/api/cron/scan":
            secret = os.environ.get("CRON_SECRET", "")
            if not secret or not hmac.compare_digest(self.headers.get("Authorization", ""), "Bearer " + secret):
                self._json({"error": "forbidden"}, 403)
                return
            SCAN.run(max_complexes=SERVERLESS_COMPLEXES, pages=SERVERLESS_PAGES, deadline=time.time() + SERVERLESS_SCAN_S)
            audit.log("scan", {"started": True, "cron": True}, actor="schedule")
            self._json({"ok": True, "items": len(load_feed().get("items", []))})
            return
        if path in LOCKED_GET and not self._specialist():
            self._json({"error": "Только для специалиста: войдите по коду"}, 401)
        elif path in ("/", "/index.html"):
            self._send(200, INDEX.read_bytes(), "text/html; charset=utf-8")
        elif path in ("/specialist", "/specialist.html"):
            self._send(200, SPECIALIST_PAGE.read_bytes(), "text/html; charset=utf-8")
        elif path.startswith("/assets/"):
            name = path[len("/assets/"):]
            target = ASSETS / name
            if re.fullmatch(r"(sat/)?[\w-]+\.[a-z]+", name) and target.suffix in ASSET_TYPES and target.is_file():   # one known subfolder, no ".."
                self._send(200, target.read_bytes(), ASSET_TYPES[target.suffix])
            else:
                self._json({"error": "Не найдено"}, 404)
        elif path == "/api/guide":
            self._json(guide(lang))
        elif path == "/api/registry":
            photos = load_images()
            self._json([asdict(c) | {"conflict": "КОНФЛИКТ" in c.document_ref, "image": photos.get(c.complex_id, {}).get("image", ""),
                                     "image_page": photos.get(c.complex_id, {}).get("page", ""), "image_source": photos.get(c.complex_id, {}).get("source", "")}
                        for c in REGISTRY])
        elif path == "/api/gallery":
            photos = load_images()
            shown = [{"title": c.names[0], "image": photos[c.complex_id]["image"], "url": photos[c.complex_id]["page"], "developer": c.developer}
                     for c in REGISTRY if c.complex_id in photos]
            known = {g["image"] for g in shown}
            shown += [{"title": i["title"], "image": i["image"], "url": i["url"], "developer": i.get("developer", "")}
                      for i in load_feed().get("items", []) if i.get("kind") == "catalog" and i.get("image") and i["image"] not in known]
            self._json(shown[:20])
        elif path == "/api/example":
            self._json(example_listing())
        elif path == "/api/health":
            self._json({"ok": True, "llm": bool(LlmConfig.from_env().api_key), "ocr": bool(ocr.key()), "stt": bool(stt.key()), "telegram": bool(telegram_bot.token())})
        elif path == "/api/dashboard":
            self._json(dashboard())
        elif path == "/api/scan/status":
            self._json(SCAN.state())
        elif path == "/api/export/xlsx":
            audit.log("export_xlsx")
            self._send(200, build_xlsx(workbook(REGISTRY, load_feed(), lang)), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       {"Content-Disposition": 'attachment; filename="adal-baspana.xlsx"'})
        elif path == "/api/export/json":
            audit.log("export_json")
            self._send(200, export_json(REGISTRY, load_feed()), "application/json; charset=utf-8",
                       {"Content-Disposition": 'attachment; filename="adal-baspana.json"'})
        elif path == "/api/audit":
            self._json(audit.recent())
        elif path == "/api/act":
            entries = act_entries(query.get("id", [""])[0])
            audit.log("act", {"records": len(entries), "single": bool(query.get("id", [""])[0]), **({"record": query["id"][0]} if query.get("id", [""])[0] else {})})
            root = act_manifest(entries)
            self._send(200, build_act(entries, REGISTRY, lang, anchor=latest_anchor(root), signer=_act_signer, satellite=SATELLITE).encode("utf-8"), "text/html; charset=utf-8")
        elif path == "/api/report":
            audit.log("report", {"format": query.get("format", ["html"])[0]})
            report = briefing(REGISTRY, load_feed(), lang)
            if query.get("format", ["html"])[0] == "md":
                self._send(200, briefing_markdown(report).encode("utf-8"), "text/markdown; charset=utf-8",
                           {"Content-Disposition": 'attachment; filename="briefing.md"'})
            else:
                self._send(200, briefing_html(report).encode("utf-8"), "text/html; charset=utf-8")
        else:
            self._json({"error": "Не найдено"}, 404)

    def _verify_act(self) -> None:
        """Check a saved act file against the published key. Open to anyone: the key is public, nothing is stored."""
        kk = "lang=kk" in self.path
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > MAX_UPLOAD:
            self._json({"error": "Файл бос немесе 2 МБ-тан үлкен" if kk else "Файл пустой или больше 2 МБ"}, 400)
            return
        public_key = published_key()
        if not public_key:
            self._json({"error": "Ашық кілт жарияланбаған" if kk else "Открытый ключ системы не опубликован"}, 503)
            return
        page = self.rfile.read(length).decode("utf-8", errors="replace")
        try:
            self._json(verify_act_page(page, public_key))
        except UnsignedActError:
            self._json({"ok": False, "unsigned": True})

    def _body(self) -> dict | None:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > MAX_BODY:
            self._json({"error": "Пустой или слишком большой запрос (до 200 КБ)"}, 400)
            return None
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except (ValueError, UnicodeDecodeError):
            self._json({"error": "Запрос не читается: ожидался JSON"}, 400)
            return None

    def _start_scan(self) -> bool:
        started = not SCAN.running
        if started:
            threading.Thread(target=SCAN.run, daemon=True).start()
        return started

    def _telegram(self) -> None:
        """Telegram webhook: only Telegram knows the secret header; the reply is sent back through the Bot API."""
        bot_token = telegram_bot.token()
        expected = telegram_bot.webhook_secret(bot_token) if bot_token else ""
        if not bot_token or not hmac.compare_digest(self.headers.get("X-Telegram-Bot-Api-Secret-Token", ""), expected):
            self._json({"error": "forbidden"}, 403)
            return
        length = int(self.headers.get("Content-Length", "0"))
        try:
            update = json.loads(self.rfile.read(min(length, 1_000_000)).decode("utf-8")) if length > 0 else {}
            kind = telegram_bot.handle(update, REGISTRY, load_feed(), bot_token,
                                       qa_llm=LlmConfig.from_env() if os.environ.get("ADAL_QA_LLM", "1") != "0" else None,
                                       pin_ok=lambda code: _pin_ok(code.strip()), on_signal=add_signal)
            if kind != "ignored":
                audit.log("telegram", {"kind": kind}, actor="bot")
        except (ValueError, OSError, KeyError) as error:
            print("telegram update failed:", type(error).__name__)   # Telegram must still get 200, or it retries the update forever
        self._json({"ok": True})

    def _post(self) -> None:
        if self.path == "/api/telegram":
            self._telegram()
            return
        if self.path.split("?", 1)[0] == "/api/act/verify":
            self._verify_act()
            return
        if self.path == "/api/auth":
            body = self._body()
            if body is not None:
                if _pin_ok(str(body.get("pin", ""))):
                    audit.log("login")
                    self._json({"token": new_session(), "idle_minutes": SESSION_IDLE_S // 60})
                else:
                    audit.log("login_fail", actor="unknown")
                    self._json({"error": "Неверный код или слишком много попыток — подождите минуту"}, 401)
        elif self.path == "/api/ocr":
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 6_000_000:
                self._json({"error": "Картинка слишком большая: до 4 МБ"}, 400)
                return
            try:
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                image = str(data.get("image", ""))
                self._json({"text": ocr.recognise(image), "render": from_data_url(image, RENDERS)})
            except ocr.OcrError as error:
                self._json({"error": str(error)}, 400)
            except ValueError:
                self._json({"error": "Запрос не читается: ожидался JSON"}, 400)
        elif self.path == "/api/stt":
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 4_000_000:
                self._json({"error": "Запись слишком длинная: до минуты"}, 400)
                return
            try:
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                self._json({"text": stt.transcribe(str(data.get("audio", "")))})
            except stt.SttError as error:
                self._json({"error": str(error)}, 400)
            except ValueError:
                self._json({"error": "Запрос не читается: ожидался JSON"}, 400)
        elif self.path == "/api/logout":
            if end_session(self.headers.get("X-Token", "")):
                audit.log("logout")
            self._json({"ok": True})
        elif self.path == "/api/scan":
            if not self._specialist():
                self._json({"error": "Только для специалиста: войдите по коду"}, 401)
            elif SERVERLESS:   # no background threads here: a short scan inside the request, bounded by the time limit
                SCAN.run(max_complexes=SERVERLESS_COMPLEXES, pages=SERVERLESS_PAGES, deadline=time.time() + SERVERLESS_SCAN_S)
                audit.log("scan", {"started": True, "serverless": True})
                self._json({"started": True, "finished": True, **SCAN.state()})
            else:
                started = self._start_scan()
                audit.log("scan", {"started": started})
                self._json({"started": started})
        elif self.path.split("?", 1)[0] == "/api/upload":
            if not self._specialist():
                self._json({"error": "Только для специалиста: войдите по коду"}, 401)
                return
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_UPLOAD:
                self._json({"error": "Файл пустой или больше 2 МБ"}, 400)
                return
            from datetime import datetime, timezone
            items, errors = parse_jsonl(self.rfile.read(length), REGISTRY,
                                        now=datetime.now(timezone.utc).isoformat(timespec="seconds"))
            if "append=1" in self.path:
                UPLOADS.extend(items)
            else:
                UPLOADS[:] = items
            save_uploads()
            audit.log("upload", {"records": len(items), "errors": len(errors), "append": "append=1" in self.path})
            self._json({"added": len(items), "errors": errors[:5]})
        elif self.path == "/api/chat":
            body = self._body()
            if body is None:
                return
            message = str(body.get("message", "")).strip()
            if not message:
                self._json({"error": "Напишите вопрос"}, 400)
                return
            config = LlmConfig.from_env() if os.environ.get("ADAL_CHAT_LLM") == "1" else None
            specialist = self._specialist()
            answer = respond(message, lang=str(body.get("lang", "ru")), specialist=specialist, registry=REGISTRY,
                             feed=load_feed(), scan_running=SCAN.running, llm=config,
                             qa_llm=LlmConfig.from_env() if os.environ.get("ADAL_QA_LLM", "1") != "0" else None, strict_lang=bool(body.get("strict")),
                             history=body.get("history") if isinstance(body.get("history"), list) else None, force_check=bool(body.get("check")))
            if answer.get("unknown_mention"):
                note_unknown(answer["unknown_mention"])
                audit.log("unknown", {"name": answer["unknown_mention"][:60]}, actor="resident")
            if answer.get("action") == "scan" and specialist:
                self._start_scan()
            if isinstance(answer.get("blocks"), list):
                answer = {**answer, "blocks": with_satellite(answer["blocks"], SATELLITE, str(body.get("lang", "ru")))}
            self._json(answer)
        elif self.path == "/api/anchor":
            if not self._specialist():
                self._json({"error": "Только для специалиста: войдите по коду"}, 401)
                return
            body = self._body() or {}
            cluster = "mainnet" if body.get("cluster") == "mainnet" else "devnet"
            entries = act_entries(str(body.get("id", "")))
            try:
                result = record_anchor(act_manifest(entries), cluster)
                audit.log("anchor", {"cluster": cluster, "signature": result["signature"], "records": len(entries)})
                self._json(result)
            except Exception as error:  # network, faucet limits, rpc errors: report, never crash the server
                self._json({"error": f"{type(error).__name__}: {error}"}, 502)
        elif self.path.split("?", 1)[0] in ("/api/registry/import", "/api/registry/restore"):
            if not self._specialist():
                self._json({"error": "Только для специалиста: войдите по коду"}, 401)
                return
            if self.path.startswith("/api/registry/restore"):
                restored = restore_backup()
                REGISTRY[:] = load_registry()
                audit.log("registry_restore", {"restored": restored})
                self._json({"restored": restored, "complexes": len({c.complex_id for c in REGISTRY})})
                return
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_UPLOAD:
                self._json({"error": "Файл пустой или больше 2 МБ"}, 400)
                return
            query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            mode = query.get("mode", ["merge"])[0]
            dry = query.get("dry", ["0"])[0] == "1"
            try:
                result = import_registry(self.rfile.read(length), mode, dry_run=dry)
            except EditError as error:
                self._json({"error": str(error)}, 400)
                return
            if result["applied"]:
                REGISTRY[:] = load_registry()
                audit.log("registry_import", {"mode": mode, "rows": result["rows"], "added": result["added"], "versioned": result["versioned"]})
            self._json(result)
        elif self.path in ("/api/registry/save", "/api/notice"):
            if not self._specialist():
                self._json({"error": "Только для специалиста: войдите по коду"}, 401)
                return
            body = self._body()
            if body is None:
                return
            if self.path == "/api/notice":
                text = str(body.get("text", ""))[:12000]
                result = notice_drafts(text, str(body.get("url", "")), str(body.get("date", "")), REGISTRY, LlmConfig.from_env())
                audit.log("notice", {"drafts": len(result["drafts"])})
                self._json(result)
                return
            try:
                result = save_registry(body.get("entry") or {})
            except EditError as error:
                self._json({"error": str(error)}, 400)
                return
            REGISTRY[:] = load_registry()
            audit.log("registry_save", {"id": result["complex_id"], "action": result["action"]})
            self._json(result)
        elif self.path == "/api/verify":
            body = self._body()
            if body is not None:
                digest = fingerprint(str(body.get("text", "")))
                hit = next((i for i in load_feed().get("items", []) if fingerprint(i.get("text", "")) == digest), None)
                self._json({"sha384": digest, "recorded": bool(hit), "captured_at": hit.get("fetched_at") if hit else None, "url": hit.get("url") if hit else None})
        elif self.path == "/api/signal":
            body = self._body()
            if body is not None:
                raw = body.get("text")
                ok = add_signal(raw if isinstance(raw, str) else "", "site")
                if ok == "duplicate":
                    self._json({"ok": True, "duplicate": True, "message": "Это объявление уже передано специалисту — повторно отправлять не нужно"})
                elif ok:
                    self._json({"ok": True})
                else:
                    self._json({"error": "Сигнал не принят: вставьте текст объявления или попробуйте позже"}, 400)
        elif self.path == "/api/check":
            body = self._body()
            if body is not None:
                raw = body.get("text")
                text = (raw if isinstance(raw, str) else "").strip()[:MAX_TEXT]
                day = str(body.get("date") or "")
                day = day if re.fullmatch(r"\d{4}-\d{2}-\d{2}", day) and _real_date(day) else None   # a wrong date means "today"
                if text:
                    self._json(public_prediction(check(text, listing_id="web", published_at=day, registry=REGISTRY)))
                else:
                    self._json({"error": "Вставьте текст объявления"}, 400)
        else:
            self._json({"error": "Не найдено"}, 404)

    def log_message(self, fmt: str, *args) -> None:  # keep request bodies, codes and keys out of logs
        return


def main() -> None:
    global PIN
    load_env()
    PIN = os.environ.get("SPECIALIST_PIN") or DEFAULT_PIN
    hfsync.pull()                        # with a store configured: restore registry, queue, audit log, anchors, uploads
    reload_state()
    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("HOST", "127.0.0.1")
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Adal Baspana: http://{host}:{port}")
    print(f"Код специалиста: {PIN}" + ("  (демо-код по умолчанию; задать свой: SPECIALIST_PIN в .env)" if PIN == DEFAULT_PIN else ""))
    server.serve_forever()


if __name__ == "__main__":
    main()
