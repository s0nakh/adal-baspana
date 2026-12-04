"""The second address (Netlify) as a fast front: python3 tools/build_netlify.py, then
    netlify deploy --prod --dir build/netlify --site <site id>

Netlify serves the pages and assets from its own CDN with cache headers, and passes only /api/* to the server on Vercel.
Before, every request (CSS, pictures) went through the proxy to the Python function and waited for it.
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "netlify"
SERVER = "https://adal-baspana-gold.vercel.app"
REDIRECTS = f"""/api/*  {SERVER}/api/:splat  200!
/specialist  /specialist.html  200
"""
HEADERS = """/assets/*
  Cache-Control: public, max-age=3600, stale-while-revalidate=604800
/*.html
  Cache-Control: public, max-age=0, must-revalidate
"""


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "web" / "assets", OUT / "assets", ignore=shutil.ignore_patterns(".DS_Store"))
    for page in ("index.html", "specialist.html"):
        shutil.copy(ROOT / "web" / page, OUT / page)
    (OUT / "_redirects").write_text(REDIRECTS, encoding="utf-8")
    (OUT / "_headers").write_text(HEADERS, encoding="utf-8")
    print(f"{OUT}: pages and assets from the CDN, /api/* -> {SERVER}")


if __name__ == "__main__":
    main()
