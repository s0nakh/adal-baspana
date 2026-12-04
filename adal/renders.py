"""Someone else's render: is the picture in an ad the photo of another complex from an open catalogue?

Fingerprint: a 128-bit difference hash of the grey picture (does each of 9x8 cells get brighter to the right, and each of 8x9
cells brighter downwards). It survives resizing, recompression and a small caption, and is computed the same way here
(from a JPEG at 1/8 size, adal/jpeg_dc.py) and in the browser (canvas). A screenshot holds the ad photo inside an app frame,
so a set of windows of the screenshot is fingerprinted and the closest one counts.
The answer is a fact with two links, never an accusation: developers do share photos with agencies and catalogues.
"""
import json
from pathlib import Path

LIBRARY = Path(__file__).resolve().parent.parent / "data" / "render_library.json"
MATCH_BITS = 20          # of 128 bits; damaged copies of one picture differ by at most 16, different pictures by 34+ (README)
GRID = 8


class Grey:
    """A grey picture with a summed-area table, so the mean of any rectangle costs four lookups."""

    def __init__(self, w: int, h: int, px: list[float]):
        self.w, self.h = w, h
        table = [0.0] * ((w + 1) * (h + 1))
        for y in range(h):
            run = 0.0
            for x in range(w):
                run += px[y * w + x]
                table[(y + 1) * (w + 1) + x + 1] = table[y * (w + 1) + x + 1] + run
        self.table = table

    def mean(self, x0: int, y0: int, x1: int, y1: int) -> float:
        x1, y1 = max(x1, x0 + 1), max(y1, y0 + 1)
        t, w = self.table, self.w + 1
        return (t[y1 * w + x1] - t[y0 * w + x1] - t[y1 * w + x0] + t[y0 * w + x0]) / ((x1 - x0) * (y1 - y0))

    def cells(self, box: tuple[int, int, int, int], cols: int, rows: int) -> list[float]:
        x0, y0, bw, bh = box
        xs = [x0 + round(bw * c / cols) for c in range(cols + 1)]
        ys = [y0 + round(bh * r / rows) for r in range(rows + 1)]
        return [self.mean(xs[c], ys[r], xs[c + 1], ys[r + 1]) for r in range(rows) for c in range(cols)]


def fingerprint(picture: "Grey", box: tuple[int, int, int, int] | None = None) -> str:
    """32 hex digits: 64 horizontal then 64 vertical brightness steps of the box (the whole picture by default)."""
    box = box or (0, 0, picture.w, picture.h)
    across = picture.cells(box, GRID + 1, GRID)
    down = picture.cells(box, GRID, GRID + 1)
    bits = [across[r * (GRID + 1) + c] < across[r * (GRID + 1) + c + 1] for r in range(GRID) for c in range(GRID)]
    bits += [down[r * GRID + c] < down[(r + 1) * GRID + c] for r in range(GRID) for c in range(GRID)]
    return f"{int(''.join('1' if b else '0' for b in bits), 2):032x}"


def distance(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


CROPS = (1.0, 0.9, 0.8, 0.7)      # the catalogue side keeps centred crops, so a trimmed repost still meets its original


def crops(picture: "Grey") -> list[str]:
    """Fingerprints of the whole catalogue picture and of its centred crops."""
    out = []
    for keep in CROPS:
        bw, bh = max(GRID + 1, round(picture.w * keep)), max(GRID + 1, round(picture.h * keep))
        out.append(fingerprint(picture, ((picture.w - bw) // 2, (picture.h - bh) // 2, bw, bh)))
    return out


def windows(w: int, h: int, ratios: list[float]) -> list[tuple[int, int, int, int]]:
    """Where an ad photo can sit in a screenshot: the whole picture, and for each catalogue width/height ratio a frame of
    full or 90% width slid down the screen in small steps."""
    boxes = [(0, 0, w, h)]
    step = max(1, round(w / 32))
    for ratio in ratios:
        for share in (1.0, 0.9):
            bw = round(w * share)
            bh = round(bw / ratio)
            if GRID < bh <= h and (bw, bh) != (w, h):
                x = (w - bw) // 2
                boxes += [(x, y, bw, bh) for y in range(0, h - bh + 1, step)]
    return boxes


def load_library(path: Path = LIBRARY) -> list[dict]:
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("pictures", [])
    except (OSError, ValueError):
        return []


def ratios(library: list[dict]) -> list[float]:
    return sorted({round(p["ratio"], 2) for p in library if p.get("ratio")})


def best_match(prints: list[str], library: list[dict], limit: int = MATCH_BITS) -> dict | None:
    """The catalogue picture closest to any window of the ad, if it is close enough; with the distance in bits."""
    best = None
    for picture in library:
        d = min(distance(fp, ref) for fp in prints for ref in picture["fingerprints"])
        if d <= limit and (best is None or d < best["bits"]):
            best = {k: v for k, v in picture.items() if k != "fingerprints"} | {"bits": d}
    return best


def match_grey(w: int, h: int, px: list[float], library: list[dict]) -> dict | None:
    picture = Grey(w, h, px)
    return best_match(list(dict.fromkeys(fingerprint(picture, box) for box in windows(w, h, ratios(library)))), library)


def match_jpeg(data: bytes, library: list[dict]) -> dict | None:
    """A JPEG (a Telegram photo, a screenshot) against the catalogue; None when nothing matches or the file is not readable."""
    from adal.jpeg_dc import JpegError, grey_eighth
    try:
        w, h, px = grey_eighth(data)
    except (JpegError, IndexError, KeyError, StopIteration):
        return None
    return match_grey(w, h, px, library)


TEXT = {
    "ru": {"other": "🔍 Картинка из объявления совпадает с фото ЖК «{name}» в открытом каталоге {source}. Если в объявлении другой ЖК, спросите продавца, чьё это фото. Совпадение картинки само по себе не нарушение: застройщики делятся фото с агентствами.",
           "known": "🔍 Картинка из объявления совпадает с фото ЖК «{name}» в открытом каталоге {source}.",
           "page": "Страница ЖК в каталоге"},
    "kk": {"other": "🔍 Хабарландырудағы сурет {source} ашық каталогындағы «{name}» ТК фотосымен сәйкес келеді. Хабарландыруда басқа ТК болса, сатушыдан бұл кімнің фотосы екенін сұраңыз. Суреттің сәйкес келуі өздігінен бұзушылық емес: құрылысшылар фотоны агенттіктермен бөліседі.",
           "known": "🔍 Хабарландырудағы сурет {source} ашық каталогындағы «{name}» ТК фотосымен сәйкес келеді.",
           "page": "Каталогтағы ТК беті"},
}


def notice(match: dict | None, ad_complex_id: str | None, lang: str) -> dict | None:
    """What to tell: nothing when the picture is the complex's own catalogue photo; the catalogue complex otherwise."""
    if not match or (ad_complex_id and match.get("complex_id") == ad_complex_id):
        return None
    t = TEXT.get(lang, TEXT["ru"])
    kind = "other" if ad_complex_id else "known"
    return {"kind": kind, "text": t[kind].format(name=match["complex"], source=match["source"]), "bits": match["bits"],
            "link": {"label": t["page"], "url": match["page"]}, "complex": match["complex"], "complex_id": match.get("complex_id")}


def from_data_url(data_url: str, library: list[dict]) -> dict | None:
    """The screenshot the site already sends for OCR (a JPEG data URL) against the catalogue."""
    import base64
    head, _, payload = str(data_url).partition(",")
    if not head.startswith("data:image/jpeg") or not payload:
        return None
    try:
        return match_jpeg(base64.b64decode(payload, validate=True), library)
    except ValueError:
        return None
