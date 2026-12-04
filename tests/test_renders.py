"""Someone else's render: the dependency-free JPEG reader and the picture fingerprint. Fixtures are synthetic pictures
made for these tests (a gradient with a blue rectangle), baseline and progressive, never catalogue photos."""
import base64
import math
from pathlib import Path

import pytest

from adal import renders
from adal.jpeg_dc import JpegError, grey_eighth

FIXTURES = Path(__file__).parent / "fixtures"
W, H = 96, 72


def original() -> list[float]:
    """Brightness of the picture the fixtures were made from, averaged over 8x8 blocks."""
    def rgb(x, y):
        if 30 <= x < 60 and 20 <= y < 45:
            return 20, 30, 200
        return int(128 + 100 * math.sin(x / 9.0)), int(128 + 90 * math.cos(y / 7.0)), (x * 3 + y * 2) % 256
    out = []
    for by in range(H // 8):
        for bx in range(W // 8):
            values = [0.299 * r + 0.587 * g + 0.114 * b for y in range(by * 8, by * 8 + 8) for x in range(bx * 8, bx * 8 + 8) for r, g, b in [rgb(x, y)]]
            out.append(sum(values) / 64)
    return out


@pytest.mark.parametrize("name", ["synthetic_baseline.jpg", "synthetic_progressive.jpg"])
def test_reader_returns_the_picture_at_one_eighth(name):
    w, h, px = grey_eighth((FIXTURES / name).read_bytes())
    assert (w, h) == (W // 8, H // 8)
    error = [abs(a - b) for a, b in zip(px, original())]
    assert sum(error) / len(error) < 3 and max(error) < 12          # JPEG loss only


def test_reader_refuses_what_it_cannot_read():
    for data in (b"", b"GIF89a....", b"\xff\xd8\xff\xd9", (FIXTURES / "synthetic_baseline.jpg").read_bytes()[:300]):
        with pytest.raises((JpegError, IndexError)):
            grey_eighth(data)


def library_of(name: str, cid: str) -> list[dict]:
    w, h, px = grey_eighth((FIXTURES / name).read_bytes())
    return [{"complex": "Тест", "complex_id": cid, "page": "https://example.org/zk", "image": "https://example.org/1.jpg", "source": "example.org",
             "ratio": w / h, "fingerprints": renders.crops(renders.Grey(w, h, px))}]


def test_the_same_picture_is_found_in_a_screenshot_and_a_different_one_is_not():
    library = library_of("synthetic_progressive.jpg", "AKT-TEST")
    w, h, px = grey_eighth((FIXTURES / "synthetic_baseline.jpg").read_bytes())
    top, bottom = [255.0] * (w * 6), [30.0] * (w * 9)                      # app header and caption around the photo
    shot = renders.match_grey(w, h + 15, top + px + bottom, library)
    assert shot and shot["complex_id"] == "AKT-TEST" and shot["bits"] <= renders.MATCH_BITS
    other = [float((r * 37 + c * 91) % 251) for r in range(h) for c in range(w)]        # an unrelated picture
    assert renders.match_grey(w, h, other, library) is None


def test_notice_names_the_catalogue_complex_but_not_the_complex_own_photo():
    found = {"complex": "Тест", "complex_id": "AKT-TEST", "page": "https://example.org/zk", "source": "example.org", "bits": 3}
    assert renders.notice(found, "AKT-TEST", "ru") is None
    other = renders.notice(found, "AKT-OTHER", "ru")
    assert other["kind"] == "other" and "«Тест»" in other["text"] and other["link"]["url"] == "https://example.org/zk"
    assert renders.notice(found, None, "kk")["text"].startswith("🔍 Хабарландырудағы сурет") and renders.notice(None, None, "ru") is None


def test_site_screenshot_data_url_is_checked_and_anything_else_is_ignored():
    library = library_of("synthetic_progressive.jpg", "AKT-TEST")
    jpeg = (FIXTURES / "synthetic_baseline.jpg").read_bytes()
    assert renders.from_data_url("data:image/jpeg;base64," + base64.b64encode(jpeg).decode(), library)["complex_id"] == "AKT-TEST"
    for bad in ("", "data:image/png;base64,AAAA", "data:image/jpeg;base64,не-base64", "data:image/jpeg;base64," + base64.b64encode(b"junk").decode()):
        assert renders.from_data_url(bad, library) is None
