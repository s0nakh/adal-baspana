"""Find a public photo for every registry complex (og:image of an open catalogue page, link-preview use)."""
import json
import re
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

from adal.match import KK_TO_RU, Complex, compact, load_registry
from adal.monitor import FetchError, _meta, fetch

IMAGES_PATH = Path(__file__).resolve().parent.parent / "data" / "images.json"
SITES = (("Korter", "https://korter.kz/{path}", "жк-{slug}-актау"), ("Kapster", "https://kapster.kz/{path}", "zk-{slug}"),
         ("Krisha", "https://m.krisha.kz/complex/show/aktau/{path}/", "{flat}"), ("Krisha", "https://m.krisha.kz/complex/show/aktau/{path}/", "{slug}"))
# Pages found by search for complexes that open catalogues do not index under a predictable slug (developer sites, Homsters).
KNOWN_PAGES = {
    "AKT-ESG-PLAZA": (("Сайт застройщика", "https://esgdevelopment.kz/esg-plaza"), ("Homsters", "https://homsters.kz/esg-company/esg-plaza")),
    "AKT-NOYA": (("Homsters", "https://homsters.kz/abzal-stroy-group/noya"),),
    "AKT-CENTRIUM": (("Сайт застройщика", "https://centrium.kz/"),),
}
KRISHA_PHOTO = re.compile(r"https://krisha-photos\.kcdn\.online/[A-Za-z0-9/_-]+/photo(?:-750x470)?\.(?:png|jpg|webp)")
GENERIC = re.compile(r"og-image-default|favicon|logo", re.IGNORECASE)


def slugs(item: Complex) -> list[str]:
    out = []
    for name in item.names:
        slug = re.sub(r"[^a-zа-я0-9]+", "-", name.lower().translate(KK_TO_RU)).strip("-")
        if slug and slug not in out:
            out.append(slug)
    return out


def find_image(item: Complex) -> dict | None:
    candidates = [(site, url) for site, url in KNOWN_PAGES.get(item.complex_id, ())]
    for slug in slugs(item):
        for site, base, pattern in SITES:
            path = urllib.parse.quote(pattern.format(slug=slug, flat=slug.replace("-", "")), safe="-")
            candidates.append((site, base.format(path=path)))
    for site, url in candidates:
        try:
            raw = fetch(url)
        except FetchError:
            continue
        image = _meta(raw, "og:image")
        if site == "Krisha":
            title = compact(_meta(raw, "og:title") or "")
            photo = KRISHA_PHOTO.search(raw)
            if photo and any(compact(name) in title for name in item.names):
                return {"image": photo.group(0), "page": urllib.parse.unquote(url), "source": site}
            continue
        if image and not GENERIC.search(image):
            return {"image": image, "page": urllib.parse.unquote(url), "source": site}
    return None


def resolve(registry: list[Complex] | None = None) -> dict[str, dict]:
    registry = registry or load_registry()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    found = load_images()
    for item in registry:
        if item.complex_id in found:
            continue
        hit = find_image(item)
        if hit:
            found[item.complex_id] = {**hit, "checked_at": now}
    IMAGES_PATH.write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return found


def load_images() -> dict[str, dict]:
    return json.loads(IMAGES_PATH.read_text(encoding="utf-8")) if IMAGES_PATH.exists() else {}
