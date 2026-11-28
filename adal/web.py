"""Local web app: `python -m adal.web` -> http://127.0.0.1:8000 (stdlib only, no secrets exposed)."""
import json
import os
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from adal.llm import LlmConfig
import threading

from adal.match import load_registry
from adal.monitor import Scan, load_feed
from adal.pipeline import check
from adal.predict import load_env, public

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "web" / "index.html"
MAX_BODY = 20_000
REGISTRY = load_registry()
SCAN = Scan()


def _dataset() -> list[dict]:
    listings = [json.loads(l) for l in (ROOT / "data" / "listings.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = []
    for row in listings:
        prediction = public(check(row["text"], listing_id=row["listing_id"], published_at=row["published_at"], registry=REGISTRY))
        rows.append({**{k: row[k] for k in ("listing_id", "text", "lang", "published_at", "channel")}, "prediction": prediction})
    return rows


class Handler(BaseHTTPRequestHandler):
    server_version = "AdalBaspana/0.1"

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload, status: int = 200) -> None:
        self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802
        if self.path in ("/", "/index.html"):
            self._send(200, INDEX.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/registry":
            self._json([{k: v for k, v in asdict(c).items()} for c in REGISTRY])
        elif self.path == "/api/dataset":
            self._json(_dataset())
        elif self.path == "/api/feed":
            self._json(load_feed())
        elif self.path == "/api/scan/status":
            self._json(SCAN.state())
        elif self.path == "/api/health":
            self._json({"ok": True, "llm": bool(LlmConfig.from_env().api_key)})
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self) -> None:  # noqa: N802
        if self.path == "/api/scan":
            started = not SCAN.running
            if started:
                threading.Thread(target=SCAN.run, daemon=True).start()
            self._json({"started": started})
            return
        if self.path != "/api/check":
            self._json({"error": "not found"}, 404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > MAX_BODY:
            self._json({"error": "body must be 1..20000 bytes"}, 400)
            return
        try:
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            text = str(body.get("text", "")).strip()
            published_at = body.get("date") or None
            if not text:
                raise ValueError("text is empty")
            config = LlmConfig.from_env() if body.get("llm") else None
            self._json(check(text, listing_id="web", published_at=published_at, registry=REGISTRY, llm=config))
        except (ValueError, json.JSONDecodeError) as error:
            self._json({"error": str(error)}, 400)

    def log_message(self, fmt: str, *args) -> None:  # keep request bodies and keys out of logs
        return


def main() -> None:
    load_env()
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Adal Baspana: http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
