"""Check every http(s) link in the README files (stdlib stand-in for `lychee --no-progress README.md`)."""
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (compatible; link-check; +hackathon)"
SOFT = {401, 403, 405, 429, 468}  # reachable but bots are refused: verify by hand


def links(text: str) -> list[str]:
    found = re.findall(r"\]\((https?://[^)\s]+)\)", text) + re.findall(r"(?<![\w(])(https?://[^\s)\"'>]+)", text)
    return sorted({u.rstrip(".,") for u in found if "img.shields.io" not in u})


def ascii_url(url: str) -> str:
    parts = urllib.parse.urlsplit(url)
    host = parts.netloc.encode("idna").decode("ascii")
    return urllib.parse.urlunsplit((parts.scheme, host, urllib.parse.quote(parts.path, safe="/%:@"),
                                    urllib.parse.quote(parts.query, safe="=&%"), ""))


def status(url: str) -> int:
    url = ascii_url(url)
    for method in ("HEAD", "GET"):
        request = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return response.status
        except urllib.error.HTTPError as error:
            if method == "GET" or error.code not in SOFT | {404, 400}:
                return error.code
        except OSError:
            if method == "GET":
                return 0
    return 0


def main() -> int:
    bad = 0
    urls = sorted({u for name in sys.argv[1:] or ["README.md", "README.kk.md", "README.en.md", "SUBMISSION.md"]
                   for u in links(Path(name).read_text(encoding="utf-8"))})
    for url in urls:
        if "127.0.0.1" in url or "localhost" in url:
            continue
        code = status(url)
        verdict = "ok" if 200 <= code < 400 else "manual" if code in SOFT else "BROKEN"
        bad += verdict == "BROKEN"
        print(f"{verdict:7} {code:3}  {url}")
    return 2 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
