"""Base of the "map of promises": python3 tools/build_map.py   (about 2 minutes, needs internet, no key)

1. A satellite picture of Aktau made by us: the clearest recent Sentinel-2 scene (Copernicus, open licence), 10.24 km square
   around the city centre, averaged to 20 m per pixel -> web/assets/sat/city.png, then city.jpg where the system has sips. No map service, no map library.
2. Where the complexes are: plots of data/sources/complex_locations.csv first, then the pins of the open korter.kz catalogue
   (list pages, allowed by robots.txt), matched to the registry by name.
Writes data/map.json: the picture, its scene and date, and every complex with its position on the picture in pixels.
What each complex shows (permit, ads, residents' reports, satellite result) is added live by the server (adal/promises.py).
"""
import csv
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adal import satellite  # noqa: E402
from adal.match import load_registry, match_complex  # noqa: E402

CENTRE = (43.665, 51.165)
CROP = 1024                  # pixels of 10 m
SHRINK = 2                   # averaged to 20 m per pixel: 512 x 512 picture
TARGET = ROOT / "data" / "map.json"
PICTURE = ROOT / "web" / "assets" / "sat" / "city.png"
JPEG_QUALITY = "72"          # the PNG is about 650 KB; a JPEG of the same picture about 130 KB, so the map opens fast on a phone
LIST = "https://korter.kz/" + urllib.parse.quote("новостройки-актау")
USER_AGENT = "Mozilla/5.0 (compatible; adal-baspana/0.3; open catalogue pins)"
CARD = re.compile(r'\{"buildingId":(\d+),"url":"([^"]+)".*?"name":"([^"]+)","address":"([^"]*)".*?"location":\{"lat":([0-9.]+),"lng":([0-9.]+)\}')


def clearest_scene() -> dict:
    today = date.today()
    found = satellite.scenes(*CENTRE, f"{today.year - 1}-{today.month:02d}-01", today.isoformat(), max_cloud=2.0)
    if not found:
        raise SystemExit("no clear scene over Aktau in the last year")
    return min(found[-8:], key=lambda s: s["cloud"])        # among the most recent ones, the clearest


def picture(scene: dict) -> tuple[bytes, int]:
    rgb = satellite.crop(scene, *CENTRE, size=CROP)
    side = CROP // SHRINK
    out = bytearray()
    for r in range(side):
        for c in range(side):
            for ch in range(3):
                total = sum(rgb[((r * SHRINK + dy) * CROP + c * SHRINK + dx) * 3 + ch] for dy in range(SHRINK) for dx in range(SHRINK))
                out.append(total // (SHRINK * SHRINK))
    return bytes(out), side


def position(scene: dict, lat: float, lon: float) -> tuple[float, float]:
    """Pixel of the point on the picture, with the same origin rule as satellite.crop."""
    step, _, left, _, minus_step, top = scene["transform"][:6]
    zone = scene["epsg"] % 100
    cx, cy = satellite.utm(*CENTRE, zone)
    origin_col, origin_row = int((cx - left) / step) - CROP // 2, int((cy - top) / minus_step) - CROP // 2
    x, y = satellite.utm(lat, lon, zone)
    return round(((x - left) / step - origin_col) / SHRINK, 1), round(((y - top) / minus_step - origin_row) / SHRINK, 1)


def catalogue_pins() -> list[dict]:
    pins = {}
    for page in range(1, 11):
        request = urllib.request.Request(LIST + (f"?page={page}" if page > 1 else ""), headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=30) as response:
            html = response.read().decode("utf-8", "replace")
        cards = CARD.findall(html)
        if not cards:
            break
        for building, path, name, address, lat, lon in cards:
            pins[building] = {"name": name, "address": address, "lat": float(lat), "lon": float(lon), "page": "https://korter.kz" + path}
        time.sleep(1)
    return list(pins.values())


def smaller(png: Path) -> Path:
    """A JPEG copy made by the system image tool where there is one (sips on macOS); the PNG stays otherwise."""
    if not shutil.which("sips"):
        return png
    jpeg = png.with_suffix(".jpg")
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", JPEG_QUALITY, str(png), "--out", str(jpeg)], check=True, capture_output=True)
    png.unlink()
    return jpeg


def main() -> None:
    scene = clearest_scene()
    rgb, side = picture(scene)
    PICTURE.parent.mkdir(parents=True, exist_ok=True)
    PICTURE.write_bytes(satellite.png(rgb, size=side, scale=1))
    picture_file = smaller(PICTURE)
    registry = load_registry()
    by_id = {c.complex_id: c for c in registry}
    points, placed = [], set()
    with open(ROOT / "data" / "sources" / "complex_locations.csv", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            lat, lon = float(row["lat"]), float(row["lon"])
            points.append({"complex_id": row["complex_id"], "name": by_id[row["complex_id"]].names[0], "lat": lat, "lon": lon,
                           "source": row["source_url"], "xy": position(scene, lat, lon)})
            placed.add(row["complex_id"])
    for pin in catalogue_pins():
        known = match_complex(pin["name"], registry).complex
        if known and known.complex_id in placed:
            continue
        name = known.names[0] if known else re.sub(r"^(ЖК|КГ|Клубный дом|Таунхаус|Апартамент отель)\s+", "", pin["name"])
        points.append({"complex_id": known.complex_id if known else None, "name": name, "lat": pin["lat"], "lon": pin["lon"],
                       "address": pin["address"], "source": pin["page"], "xy": position(scene, pin["lat"], pin["lon"])})
        if known:
            placed.add(known.complex_id)
    inside = [p for p in points if 0 <= p["xy"][0] < side and 0 <= p["xy"][1] < side]
    TARGET.write_text(json.dumps({
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "picture": {"src": "/assets/sat/" + picture_file.name, "size": side, "metres_per_pixel": 10 * SHRINK, "scene": scene["id"], "date": scene["date"],
                    "credit": "Copernicus Sentinel-2 (ESA), contains modified Copernicus Sentinel data"},
        "points": inside, "outside": [p["name"] for p in points if p not in inside]}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{scene['id']} {scene['date']}: {len(inside)} complexes on the map, {sum(1 for p in inside if p['complex_id'])} from the registry; "
          f"outside the picture: {', '.join(p['name'] for p in points if p not in inside) or 'none'}")


if __name__ == "__main__":
    main()
