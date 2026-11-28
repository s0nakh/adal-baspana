"""Web app: `python -m adal.web` -> http://127.0.0.1:8000 (stdlib only).

Public: site, registry, visitor chat. Specialist only (X-Token from the access code): feed, scan, exports, briefing.
"""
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
from adal.images import load_images
from adal.llm import LlmConfig
from adal.match import load_registry
from adal.monitor import Scan, load_feed
from datetime import datetime, timezone

from adal import audit
from adal.act import build as build_act, fingerprint, manifest
from adal.solana import anchor as anchor_hash
from adal.ad_law import applies, check_ad
from adal.pipeline import check, public_prediction
from adal.predict import load_env
from adal.upload import parse_jsonl
from adal.reports import briefing, briefing_html, briefing_markdown, export_json, problem_complexes, workbook
from adal.xlsx import build_xlsx

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "web" / "index.html"
MAX_BODY = 20_000
REGISTRY = load_registry()
SCAN = Scan()
TOKEN = secrets.token_urlsafe(24)
PIN = ""
UPLOADS: list[dict] = []
MAX_UPLOAD = 2_000_000
DEFAULT_PIN = "123"
_attempts: list[float] = []
MAX_ATTEMPTS_PER_MIN = 6
LOCKED_GET = ("/api/audit", "/api/act", "/api/dashboard", "/api/scan/status", "/api/export/xlsx", "/api/export/json", "/api/report")


def _pin_ok(candidate: str) -> bool:
    now = time.time()
    _attempts[:] = [t for t in _attempts if now - t < 60]
    if len(_attempts) >= MAX_ATTEMPTS_PER_MIN:
        return False
    _attempts.append(now)
    return hmac.compare_digest(candidate.encode(), PIN.encode())


def _with_photos(items: list[dict]) -> list[dict]:
    photos = load_images()
    for entry in items:
        cid = (entry.get("prediction") or {}).get("complex_id")
        if not entry.get("image") and cid in photos:
            entry["image"] = photos[cid]["image"]
    return items


EXAMPLE_ID = "AKT-R-017"


def example_listing() -> dict:
    """One real public Instagram post from the organisers' validation set (phones already masked), for the 'try it' button."""
    path = Path(__file__).resolve().parent.parent / "data" / "listings_val.jsonl"
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["listing_id"] == EXAMPLE_ID:
            return {"text": row["text"], "id": EXAMPLE_ID}
    return {"text": ""}


QUEUE = Path(__file__).resolve().parent.parent / "data" / "unknown_queue.json"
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


ANCHORS = Path(__file__).resolve().parent.parent / "data" / "anchors.jsonl"


def act_entries(wanted: str) -> list[dict]:
    return [i for i in load_feed().get("items", []) + UPLOADS if (i.get("id") == wanted if wanted else i.get("priority") == "high")]


def act_manifest(entries: list[dict]) -> str:
    return manifest([fingerprint(e.get("text", "")) for e in entries])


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
    items = _with_ad23(UPLOADS + _with_photos(feed.get("items", [])))
    problems = problem_complexes(REGISTRY, feed)
    return {"scanned_at": feed.get("scanned_at"), "sources": feed.get("sources", {}), "problems": problems, "items": items,
            "ad23": _ad23_counts(items), "unknown_queue": unknown_queue(), "counts": {"registry": len(REGISTRY), "problem": len(problems), "items": len(items),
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
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload, status: int = 200) -> None:
        self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _specialist(self) -> bool:
        return hmac.compare_digest(self.headers.get("X-Token", "").encode(), TOKEN.encode())

    def do_GET(self) -> None:  # noqa: N802
        parts = urllib.parse.urlsplit(self.path)
        query = urllib.parse.parse_qs(parts.query)
        lang = query.get("lang", ["ru"])[0]
        lang = lang if lang in ("ru", "kk") else "ru"
        path = parts.path
        if path in LOCKED_GET and not self._specialist():
            self._json({"error": "specialist access only"}, 401)
        elif path in ("/", "/index.html"):
            self._send(200, INDEX.read_bytes(), "text/html; charset=utf-8")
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
            self._json({"ok": True, "llm": bool(LlmConfig.from_env().api_key)})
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
            audit.log("act", {"records": len(entries), "single": bool(query.get("id", [""])[0])})
            root = act_manifest(entries)
            self._send(200, build_act(entries, REGISTRY, lang, anchor=latest_anchor(root)).encode("utf-8"), "text/html; charset=utf-8")
        elif path == "/api/report":
            audit.log("report", {"format": query.get("format", ["html"])[0]})
            report = briefing(REGISTRY, load_feed(), lang)
            if query.get("format", ["html"])[0] == "md":
                self._send(200, briefing_markdown(report).encode("utf-8"), "text/markdown; charset=utf-8",
                           {"Content-Disposition": 'attachment; filename="briefing.md"'})
            else:
                self._send(200, briefing_html(report).encode("utf-8"), "text/html; charset=utf-8")
        else:
            self._json({"error": "not found"}, 404)

    def _body(self) -> dict | None:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > MAX_BODY:
            self._json({"error": "body must be 1..20000 bytes"}, 400)
            return None
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except (ValueError, UnicodeDecodeError):
            self._json({"error": "invalid json"}, 400)
            return None

    def _start_scan(self) -> bool:
        started = not SCAN.running
        if started:
            threading.Thread(target=SCAN.run, daemon=True).start()
        return started

    def do_POST(self) -> None:  # noqa: N802
        if self.path == "/api/auth":
            body = self._body()
            if body is not None:
                if _pin_ok(str(body.get("pin", ""))):
                    audit.log("login")
                    self._json({"token": TOKEN})
                else:
                    audit.log("login_fail", actor="unknown")
                    self._json({"error": "wrong code or too many attempts"}, 401)
        elif self.path == "/api/scan":
            if not self._specialist():
                self._json({"error": "specialist access only"}, 401)
            else:
                started = self._start_scan()
                audit.log("scan", {"started": started})
                self._json({"started": started})
        elif self.path.split("?", 1)[0] == "/api/upload":
            if not self._specialist():
                self._json({"error": "specialist access only"}, 401)
                return
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_UPLOAD:
                self._json({"error": "file must be 1..2000000 bytes"}, 400)
                return
            from datetime import datetime, timezone
            items, errors = parse_jsonl(self.rfile.read(length).decode("utf-8", errors="replace"), REGISTRY,
                                        now=datetime.now(timezone.utc).isoformat(timespec="seconds"))
            if "append=1" in self.path:
                UPLOADS.extend(items)
            else:
                UPLOADS[:] = items
            audit.log("upload", {"records": len(items), "errors": len(errors), "append": "append=1" in self.path})
            self._json({"added": len(items), "errors": errors[:5]})
        elif self.path == "/api/chat":
            body = self._body()
            if body is None:
                return
            message = str(body.get("message", "")).strip()
            if not message:
                self._json({"error": "message is empty"}, 400)
                return
            config = LlmConfig.from_env() if os.environ.get("ADAL_CHAT_LLM") == "1" else None
            specialist = self._specialist()
            answer = respond(message, lang=str(body.get("lang", "ru")), specialist=specialist, registry=REGISTRY,
                             feed=load_feed(), scan_running=SCAN.running, llm=config,
                             qa_llm=LlmConfig.from_env() if os.environ.get("ADAL_QA_LLM", "1") != "0" else None, strict_lang=bool(body.get("strict")))
            if answer.get("unknown_mention"):
                note_unknown(answer["unknown_mention"])
                audit.log("unknown", {"name": answer["unknown_mention"][:60]}, actor="resident")
            if answer.get("action") == "scan" and specialist:
                self._start_scan()
            self._json(answer)
        elif self.path == "/api/anchor":
            if not self._specialist():
                self._json({"error": "specialist access only"}, 401)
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
        elif self.path == "/api/verify":
            body = self._body()
            if body is not None:
                digest = fingerprint(str(body.get("text", "")))
                hit = next((i for i in load_feed().get("items", []) if fingerprint(i.get("text", "")) == digest), None)
                self._json({"sha256": digest, "recorded": bool(hit), "captured_at": hit.get("fetched_at") if hit else None, "url": hit.get("url") if hit else None})
        elif self.path == "/api/check":
            body = self._body()
            if body is not None:
                text = str(body.get("text", "")).strip()
                self._json(public_prediction(check(text, listing_id="web", published_at=body.get("date") or None, registry=REGISTRY))
                           if text else {"error": "text is empty"})
        else:
            self._json({"error": "not found"}, 404)

    def log_message(self, fmt: str, *args) -> None:  # keep request bodies, codes and keys out of logs
        return


def main() -> None:
    global PIN
    load_env()
    PIN = os.environ.get("SPECIALIST_PIN") or DEFAULT_PIN
    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("HOST", "127.0.0.1")
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Adal Baspana: http://{host}:{port}")
    print(f"Код специалиста: {PIN}" + ("  (демо-код по умолчанию; задать свой: SPECIALIST_PIN в .env)" if PIN == DEFAULT_PIN else ""))
    server.serve_forever()


if __name__ == "__main__":
    main()
