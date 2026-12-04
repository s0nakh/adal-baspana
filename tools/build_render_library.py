"""Catalogue of complex pictures for the "someone else's render" check: python3 tools/build_render_library.py

Reads the open korter.kz catalogue of Aktau new builds (list pages, allowed by its robots.txt) and the photos already linked in
data/images.json, downloads each complex's main picture, and stores its fingerprint (adal/renders.py) with the complex name,
the catalogue page and the picture address. Pictures are not kept, only fingerprints and links. Rerun monthly.
"""
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adal.jpeg_dc import JpegError, grey_eighth  # noqa: E402
from adal.match import load_registry, match_complex  # noqa: E402
from adal.renders import LIBRARY, MATCH_BITS, Grey, crops  # noqa: E402

LIST = "https://korter.kz/" + urllib.parse.quote("новостройки-актау")
PAGES = 10
USER_AGENT = "Mozilla/5.0 (compatible; adal-baspana/0.3; open catalogue pictures)"
PAUSE_S = 1.0
CARD = re.compile(r'\{"buildingId":(\d+),"url":"([^"]+)","images":\[\{"mediaSrc":\{"default":\{"x1":"[^"]+","x2":"([^"]+)"\}\}\}[^\]]*\],"name":"([^"]+)"')


def get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def catalogue() -> list[dict]:
    found = {}
    for page in range(1, PAGES + 1):
        html = get(LIST + (f"?page={page}" if page > 1 else "")).decode("utf-8", "replace")
        cards = CARD.findall(html)
        if not cards:
            break
        for building, path, image, name in cards:
            found[building] = {"complex": name, "page": "https://korter.kz" + path, "image": image, "source": "korter.kz"}
        time.sleep(PAUSE_S)
    return list(found.values())


def linked() -> list[dict]:
    images = json.loads((ROOT / "data" / "images.json").read_text(encoding="utf-8"))
    return [{"complex": cid, "page": item["page"], "image": item["image"], "source": item["source"]} for cid, item in images.items()]


PICTURE_ID = re.compile(r"/(\d+)\.\w+$")


def picture_id(url: str) -> str:
    """The catalogue serves one picture in several sizes (.../840x630/27022.jpg, .../1280x960/27022.jpg): keep it once."""
    found = PICTURE_ID.search(url)
    return found.group(1) if found else url


def named(item: dict, registry) -> dict:
    """Registry id and name when the catalogue complex is in the registry, else the catalogue name without «ЖК»."""
    by_id = {c.complex_id: c for c in registry}
    known = by_id.get(item["complex"]) or match_complex(item["complex"], registry).complex
    name = known.names[0] if known else re.sub(r"^(ЖК|КГ|Клубный дом|Таунхаус)\s+", "", item["complex"])
    return {**item, "complex": name, "complex_id": known.complex_id if known else None}


def main() -> None:
    registry = load_registry()
    pictures, seen = [], set()
    for item in catalogue() + linked():
        if picture_id(item["image"]) in seen:
            continue
        seen.add(picture_id(item["image"]))
        item = named(item, registry)
        try:
            w, h, px = grey_eighth(get(item["image"]))
        except (OSError, JpegError, IndexError, KeyError, StopIteration) as error:
            print(f"skipped {item['complex']}: {error}", file=sys.stderr)
            continue
        pictures.append({**item, "ratio": round(w / h, 3), "fingerprints": crops(Grey(w, h, px))})
        print(f"{item['complex']:32} {pictures[-1]['fingerprints'][0]}")
        time.sleep(PAUSE_S / 4)
    LIBRARY.write_text(json.dumps({"built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "match_bits": MATCH_BITS,
                                   "pictures": pictures}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(pictures)} pictures")


if __name__ == "__main__":
    main()
