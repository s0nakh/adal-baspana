"""Vercel entry point: the same server as `python -m adal.web`, as a serverless function.

The code folder is read-only there, so state lives in /tmp and is kept in the private Hugging Face dataset (adal/hfsync.py).
"""
import os
import sys
import urllib.parse

os.environ.setdefault("ADAL_STATE_DIR", "/tmp/adal-state")
os.environ.setdefault("ADAL_SERVERLESS", "1")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adal import hfsync, web  # noqa: E402

web.PIN = os.environ.get("SPECIALIST_PIN") or web.DEFAULT_PIN
hfsync.pull()
web.reload_state()


class handler(web.Handler):  # noqa: N801  (the name Vercel looks for)
    def _restore_path(self) -> None:
        """Vercel rewrites every URL to /api/index?__path=/original; put the original path (and its own query) back."""
        parts = urllib.parse.urlsplit(self.path)
        if parts.path.rstrip("/") != "/api/index":
            return
        query = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
        original = next((v for k, v in query if k == "__path"), "/") or "/"
        rest = urllib.parse.urlencode([(k, v) for k, v in query if k != "__path"])
        self.path = ("/" + original.lstrip("/")) + ("?" + rest if rest else "")

    def do_GET(self) -> None:  # noqa: N802
        self._restore_path()
        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802
        self._restore_path()
        super().do_POST()
