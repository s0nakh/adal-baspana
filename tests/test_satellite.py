"""Satellite plot check: projection, tile decoding, composites, the change measure and the act that fixes the pictures."""
import json
import struct
import zlib

import pytest

from adal import act_satellite, satellite
from adal.act import build, fingerprint, manifest, verify_page
from adal import pqsign

SIZE, TILE = 32, 16


def pixel(r, c):
    return bytes(((r * 7 + c) % 256, (c * 5) % 256, (r * 3) % 256))


def tiff() -> bytes:
    """A 32x32 RGB image in 16x16 deflate tiles with horizontal predictor, laid out like a Sentinel-2 TCI.tif."""
    tiles = []
    for tr in range(SIZE // TILE):
        for tc in range(SIZE // TILE):
            raw = bytearray()
            for r in range(tr * TILE, tr * TILE + TILE):
                row = b"".join(pixel(r, c) for c in range(tc * TILE, tc * TILE + TILE))
                raw += bytes([row[i] if i < 3 else (row[i] - row[i - 3]) & 255 for i in range(len(row))])
            tiles.append(zlib.compress(bytes(raw)))
    tags = [(256, 3, 1, SIZE), (257, 3, 1, SIZE), (259, 3, 1, 8), (277, 3, 1, 3), (317, 3, 1, 2), (322, 3, 1, TILE), (323, 3, 1, TILE)]
    ifd_at = 8
    index_at = ifd_at + 2 + 12 * (len(tags) + 2) + 4
    counts_at = index_at + 4 * len(tiles)
    data_at = counts_at + 4 * len(tiles)
    offsets, at = [], data_at
    for t in tiles:
        offsets.append(at)
        at += len(t)
    tags += [(324, 4, len(tiles), index_at), (325, 4, len(tiles), counts_at)]
    out = b"II*\x00" + struct.pack("<I", ifd_at) + struct.pack("<H", len(tags))
    out += b"".join(struct.pack("<HHII", *t) for t in tags) + b"\x00\x00\x00\x00"
    out += struct.pack(f"<{len(tiles)}I", *offsets) + struct.pack(f"<{len(tiles)}I", *map(len, tiles))
    return out + b"".join(tiles)


def test_utm_matches_reference_values():
    assert satellite.utm(0.0, 51.0, 39) == pytest.approx((500000.0, 0.0), abs=0.01)
    assert satellite.utm(45.0, 51.0, 39)[1] == pytest.approx(4982950.40, abs=0.05)     # northing of 45°N on the central meridian


def test_crop_decodes_tiles_across_a_tile_border(monkeypatch):
    image = tiff()
    monkeypatch.setattr(satellite, "_range", lambda url, start, length: image[start:start + length])
    satellite._header.cache_clear()
    satellite._tile_at.cache_clear()
    scene = {"url": "mem://tci", "epsg": 32639, "transform": [10, 0, 0, 0, -10, 0]}
    monkeypatch.setattr(satellite, "utm", lambda lat, lon, zone: (165.0, -165.0))     # pixel (16, 16): a corner of four tiles
    got = satellite.crop(scene, 0, 0, size=8)
    assert got == b"".join(pixel(r, c) for r in range(12, 20) for c in range(12, 20))
    satellite._header.cache_clear()
    satellite._tile_at.cache_clear()


def test_composite_outvotes_a_passing_cloud_and_similarity_reads_the_plot():
    ground = bytes(v % 256 for v in range(64 * 64 * 3))
    cloud = bytes([255]) * len(ground)
    assert satellite.composite([ground, cloud, ground]) == ground
    assert satellite.similarity(ground, ground) == 1.0
    built = bytearray(ground)
    for k in range(64 * 64):
        if max(abs(k // 64 - 32), abs(k % 64 - 32)) <= 10 and (k // 64 + k % 64) % 3 == 0:
            built[3 * k:3 * k + 3] = b"\x00\x00\x00"                                  # shadows of a new frame on the plot
    score = satellite.similarity(ground, bytes(built))
    assert score < satellite.CHANGED_BELOW and satellite.verdict(score) == "changed"
    assert satellite.verdict(0.95) == "same" and satellite.verdict(0.9) == "unclear" and satellite.verdict(0.5, control=0.8) == "unclear"
    history = satellite.steps({2026: bytes(built), 2024: ground, 2025: ground})
    assert [(h["from"], h["to"]) for h in history] == [(2024, 2025), (2025, 2026)] and history[0]["score"] == 1.0 and history[1]["score"] == score


def test_png_is_a_valid_image_of_the_right_size():
    data = satellite.png(bytes(3 * 4 * 4), size=4, scale=2)
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", data[16:24]) == (8, 8)
    idat = struct.unpack(">I", data[33:37])[0]                                       # the IDAT chunk follows the 25-byte IHDR
    assert data[37:41] == b"IDAT" and len(zlib.decompress(data[41:41 + idat])) == 8 * (1 + 8 * 3)


PLOT = {"lat": 43.6, "lon": 51.1, "location_source": "https://example.org/map", "location_note": "метка каталога", "accessed": "2026-12-04",
        "compared": [2025, 2026], "score": 0.74, "control": 0.95, "verdict": "changed",
        "steps": [{"from": 2024, "to": 2025, "score": 0.5}, {"from": 2025, "to": 2026, "score": 0.74}],
        "autumns": [{"year": 2024, "image": "/assets/sat/none.png", "composite_sha384": "a" * 96, "scenes": [{"id": "S2B_X", "date": "2024-09-16", "cloud": 0.1, "crop_sha384": "c" * 96}]},
                    {"year": 2026, "image": "/assets/sat/none.png", "composite_sha384": "b" * 96, "scenes": [{"id": "S2B_Y", "date": "2026-09-11", "cloud": 0.2, "crop_sha384": "d" * 96}]}]}
ENTRY = {"title": "ЖК Тест", "text": "ЖК Тест: бронь 500 000 тг", "fetched_at": "2026-12-04T10:00:00+00:00",
         "prediction": {"risk": "red", "complex_id": "AKT-TEST", "flags": [], "evidence": []}}
SEED = bytes(range(32))


def test_signed_act_fixes_the_satellite_pictures_in_its_manifest():
    page = build([ENTRY], [], "ru", satellite={"AKT-TEST": PLOT}, signer=lambda root, content: pqsign.sign_manifest(root, SEED, content))
    assert "S2B_Y" in page and "заметно изменился" in page and "a" * 96 in page
    assert "Ранее участок заметно менялся: 2024→2025" in page and "2025→2026 0,74" in page
    result = verify_page(page, pqsign.keypair(SEED)[0])
    assert result["ok"] and result["records"] == 3
    assert result["manifest"] == manifest([fingerprint(ENTRY["text"]), "a" * 96, "b" * 96])
    assert not verify_page(page.replace("b" * 96, "e" * 96), pqsign.keypair(SEED)[0])["ok"]


def test_act_without_a_checked_plot_is_unchanged():
    assert build([ENTRY], [], "kk", now=None).count("🛰") == 0
    assert "🛰" not in build([ENTRY], [], "ru", satellite={"AKT-OTHER": PLOT})


def test_verdict_blocks_get_the_pictures_and_a_broken_file_gives_none(tmp_path):
    blocks = act_satellite.with_satellite([{"type": "verdict", "complex_id": "AKT-TEST"}, {"type": "text"}], {"AKT-TEST": PLOT}, "kk")
    assert blocks[0]["satellite"]["verdict"] == "changed" and [i["year"] for i in blocks[0]["satellite"]["images"]] == [2024, 2026]
    assert blocks[0]["satellite"]["text"].startswith("Соңғы бір жылда") and "Жылдар бойынша" in blocks[0]["satellite"]["history"]
    assert "satellite" not in blocks[1]
    broken = tmp_path / "satellite.json"
    broken.write_text("{не json", encoding="utf-8")
    assert act_satellite.load_plots(broken) == {} and act_satellite.load_plots(tmp_path / "none.json") == {}
    broken.write_text(json.dumps({"plots": {"AKT-TEST": PLOT}}), encoding="utf-8")
    assert act_satellite.load_plots(broken)["AKT-TEST"]["score"] == 0.74

