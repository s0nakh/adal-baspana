"""Open satellite evidence for a construction plot: Sentinel-2 L2A true-colour scenes (Copernicus, free and open licence)
read from the public AWS archive through the Earth Search STAC API. No key, no account, standard library only.

Only the small part of a 110 km scene around the plot is downloaded: the scene is a cloud-optimised GeoTIFF, so one HTTP range
request reads its tile index and one more reads the 1024x1024 tile (10 m per pixel) that holds the plot.
The change measure is deliberately plain, so a specialist can explain it: for each autumn the clear scenes are merged into one
median picture, and the brightness pattern of the 200 m plot square is correlated between consecutive autumns.
A finished building or an untouched lot keeps its pattern (correlation near 1); a new foundation, frame or demolition breaks it.
"""
import hashlib
import json
import math
import statistics
import struct
from functools import lru_cache
import urllib.request
import zlib

STAC = "https://earth-search.aws.element84.com/v1/search"
COLLECTION = "sentinel-2-l2a"
USER_AGENT = "adal-baspana/0.3 (open data; satellite plot check)"
TIMEOUT_S = 60
CROP = 64            # pixels per side of the saved picture: 640 m at 10 m per pixel
PLOT = 10            # half side of the plot box in pixels: a 200 m square around the catalogue pin
CHANGED_BELOW = 0.88  # plot correlation between two consecutive autumns. On 8 Aktau plots (data/satellite.json) finished
SAME_FROM = 0.92      # complexes keep 0.92-0.98 year to year, plots under construction drop to 0.34-0.85
CONTROL_FROM = 0.90   # the two halves of the newest autumn must agree at least this well, else the plot is reported as unclear

_TAGS = {256: "width", 257: "height", 259: "compression", 277: "samples", 317: "predictor", 322: "tile_w", 323: "tile_h",
         324: "offsets", 325: "counts"}
_TYPE = {3: ("H", 2), 4: ("I", 4), 16: ("Q", 8)}


def _get(url: str, data: bytes | None = None, headers: dict | None = None) -> bytes:
    request = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT, **(headers or {})})
    with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
        return response.read()


def _range(url: str, start: int, length: int) -> bytes:
    return _get(url, headers={"Range": f"bytes={start}-{start + length - 1}"})


def utm(lat: float, lon: float, zone: int) -> tuple[float, float]:
    """WGS84 latitude/longitude to UTM easting/northing (northern hemisphere), the projection Sentinel-2 tiles are stored in."""
    a, f, k0 = 6378137.0, 1 / 298.257223563, 0.9996
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    phi, lam = math.radians(lat), math.radians(lon - ((zone - 1) * 6 - 180 + 3))
    n = a / math.sqrt(1 - e2 * math.sin(phi) ** 2)
    t, c = math.tan(phi) ** 2, ep2 * math.cos(phi) ** 2
    big_a = math.cos(phi) * lam
    m = a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * phi - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * phi)
             + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * phi) - (35 * e2 ** 3 / 3072) * math.sin(6 * phi))
    x = k0 * n * (big_a + (1 - t + c) * big_a ** 3 / 6 + (5 - 18 * t + t * t + 72 * c - 58 * ep2) * big_a ** 5 / 120) + 500000
    y = k0 * (m + n * math.tan(phi) * (big_a ** 2 / 2 + (5 - t + 9 * c + 4 * c * c) * big_a ** 4 / 24
                                       + (61 - 58 * t + t * t + 600 * c - 330 * ep2) * big_a ** 6 / 720))
    return x, y


def scenes(lat: float, lon: float, start: str, end: str, max_cloud: float = 5.0) -> list[dict]:
    """Clear scenes over the point, oldest first: id, date, cloud cover, URL of the true-colour image and its geo transform."""
    query = {"collections": [COLLECTION], "intersects": {"type": "Point", "coordinates": [lon, lat]},
             "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z", "query": {"eo:cloud_cover": {"lt": max_cloud}}, "limit": 200,
             "sortby": [{"field": "properties.datetime", "direction": "asc"}]}
    found = json.loads(_get(STAC, json.dumps(query).encode(), {"Content-Type": "application/json"}))
    out = []
    for item in found.get("features", []):
        visual = item["assets"]["visual"]
        props = item["properties"]
        out.append({"id": item["id"], "date": props["datetime"][:10], "cloud": round(props["eo:cloud_cover"], 2),
                    "url": visual["href"], "epsg": int(props.get("proj:epsg") or str(props.get("proj:code", "")).split(":")[-1]),
                    "transform": visual["proj:transform"]})
    return out


def _ifd(head: bytes) -> dict:
    """The first image directory (full resolution) of a little-endian TIFF: size, tiling and where each tile is."""
    if head[:4] != b"II*\x00":
        raise ValueError("not a little-endian classic TIFF")
    offset = struct.unpack_from("<I", head, 4)[0]
    tags = {}
    for k in range(struct.unpack_from("<H", head, offset)[0]):
        tag, kind, count, value = struct.unpack_from("<HHII", head, offset + 2 + 12 * k)
        if tag in _TAGS:
            tags[_TAGS[tag]] = (kind, count, value)
    for key in ("offsets", "counts"):
        kind, count, where = tags[key]
        fmt, size = _TYPE[kind]
        if where + count * size > len(head):
            raise ValueError("tile index lies outside the header that was read")
        tags[key] = list(struct.unpack_from(f"<{count}{fmt}", head, where))
    plain = {k: v[2] for k, v in tags.items() if isinstance(v, tuple)}
    if plain.get("compression") != 8 or plain.get("samples") != 3:
        raise ValueError("expected deflate-compressed RGB tiles")
    return {**plain, "offsets": tags["offsets"], "counts": tags["counts"]}


@lru_cache(maxsize=8)
def _header(url: str) -> dict:
    return _ifd(_range(url, 0, 65536))


@lru_cache(maxsize=24)
def _tile_at(url: str, index: int) -> tuple[bytes, ...]:
    """One decoded 1024x1024 tile (3 MB); the few tiles a city needs stay cached while one run reads all its plots."""
    return tuple(bytes(row) for row in _tile(url, _header(url), index))


def _tile(url: str, info: dict, index: int) -> list[bytearray]:
    raw = zlib.decompress(_range(url, info["offsets"][index], info["counts"][index]))
    width, rows = info["tile_w"] * 3, []
    for r in range(info["tile_h"]):
        row = bytearray(raw[r * width:(r + 1) * width])
        if info.get("predictor") == 2:                   # horizontal differencing, per colour channel
            for i in range(3, width):
                row[i] = (row[i] + row[i - 3]) & 255
        rows.append(row)
    return rows


def crop(scene: dict, lat: float, lon: float, size: int = CROP) -> bytes:
    """size x size RGB pixels centred on the point, row by row (3 bytes per pixel)."""
    x, y = utm(lat, lon, scene["epsg"] % 100)
    step, _, left, _, minus_step, top = scene["transform"][:6]
    col, row = int((x - left) / step) - size // 2, int((y - top) / minus_step) - size // 2
    info = _header(scene["url"])
    per_row = math.ceil(info["width"] / info["tile_w"])
    out = bytearray()
    for r in range(row, row + size):
        for c in range(col, col + size):
            if not (0 <= r < info["height"] and 0 <= c < info["width"]):
                raise ValueError("the plot is outside this scene")
            index = (r // info["tile_h"]) * per_row + c // info["tile_w"]
            pixel = (c % info["tile_w"]) * 3
            out += _tile_at(scene["url"], index)[r % info["tile_h"]][pixel:pixel + 3]
    return bytes(out)


def _brightness(rgb: bytes) -> list[float]:
    return [0.299 * rgb[i] + 0.587 * rgb[i + 1] + 0.114 * rgb[i + 2] for i in range(0, len(rgb), 3)]


def composite(crops: list[bytes]) -> bytes:
    """Per-pixel, per-channel median of several clear scenes of one season: a passing cloud, car park or shadow is outvoted.
    median_low keeps whole numbers, so the result and its SHA-384 are the same on every machine."""
    return bytes(statistics.median_low(values) for values in zip(*crops))


def similarity(before: bytes, after: bytes, size: int = CROP, plot: int = PLOT) -> float:
    """Pearson correlation of brightness on the plot square between two composites: 1.0 is the same picture.
    Correlation ignores an overall brighter or darker season, so only a change of the pattern on the ground lowers it."""
    centre = size // 2
    keep = [k for k in range(size * size) if max(abs(k // size - centre), abs(k % size - centre)) <= plot]
    a, b = _brightness(before), _brightness(after)
    a, b = [a[k] for k in keep], [b[k] for k in keep]
    mean_a, mean_b = sum(a) / len(a), sum(b) / len(b)
    spread = math.sqrt(sum((x - mean_a) ** 2 for x in a) * sum((y - mean_b) ** 2 for y in b))
    return round(sum((x - mean_a) * (y - mean_b) for x, y in zip(a, b)) / spread, 3) if spread else 1.0


def verdict(score: float, control: float = 1.0) -> str:
    """changed / unclear / same for one year step; a noisy control (clouds, haze inside one season) makes it unclear."""
    if control < CONTROL_FROM:
        return "unclear"
    return "changed" if score < CHANGED_BELOW else "same" if score >= SAME_FROM else "unclear"


def steps(composites: dict[int, bytes]) -> list[dict]:
    """Year-to-year scores, oldest first: when the plot changed, not only whether it did."""
    years = sorted(composites)
    return [{"from": a, "to": b, "score": similarity(composites[a], composites[b])} for a, b in zip(years, years[1:])]


def png(rgb: bytes, size: int = CROP, scale: int = 4) -> bytes:
    """The crop as a PNG, each pixel enlarged scale x scale so 10 m pixels stay visible as squares."""
    lines = (b"".join(rgb[(r * size + c) * 3:(r * size + c) * 3 + 3] * scale for c in range(size)) for r in range(size))
    rows = b"".join((b"\x00" + line) * scale for line in lines)
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))  # noqa: E731
    header = struct.pack(">IIBBBBB", size * scale, size * scale, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")


def fingerprint(rgb: bytes) -> str:
    """SHA-384 of the raw pixels: anyone can download the same scene, cut the same square and get the same value."""
    return hashlib.sha384(rgb).hexdigest()
