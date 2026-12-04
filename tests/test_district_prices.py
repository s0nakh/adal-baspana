"""Microdistrict medians: the address parser, the district-or-city choice of median_for and the catalogue build."""
import csv
from pathlib import Path

import pytest

from adal.signals import median_for, microdistrict_id
from tools.build_district_prices import MIN_COMPLEXES, district_rows

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("address, expected", [
    ("мкрн 29а, 38/8", "AKTAU-MKR-29A"), ("14-й микрорайон, 14/1", "AKTAU-MKR-14"), ("микрорайон 40, д2", "AKTAU-MKR-40"),
    ("32в мкрн", "AKTAU-MKR-32V"), ("микрорайон №16, уч №33/2", "AKTAU-MKR-16"), ("мкрн 20-й, 20а", "AKTAU-MKR-20"),
    ("г. Актау", None), ("мкрн Самал-2", None), ("База отдыха Теплый пляж, 120", None), ("unknown", None), (None, None)])
def test_microdistrict_is_read_from_real_addresses(address, expected):
    assert microdistrict_id(address) == expected


ROWS = (("2026-11", 300_000, "AKTAU-MKR-14"), ("2026-11", 400_000, "AKTAU-CITY"), ("2026-10", 410_000, "AKTAU-CITY"),
        ("2026-12", 200_000, "AKTAU-MKR-29A"))


def test_median_uses_the_district_when_it_has_rows_in_the_window():
    assert median_for("2026-12-10", "AKTAU-MKR-14", ROWS) == (300_000, "AKTAU-MKR-14 2025-12..2026-11 (1 мес.)")


def test_median_falls_back_to_the_city_outside_the_district_window_or_for_unknown_districts():
    city = (405_000, "AKTAU-CITY 2025-12..2026-11 (2 мес.)")
    assert median_for("2026-12-10", "AKTAU-MKR-29A", ROWS) == city   # its only row is the listing month itself
    assert median_for("2026-12-10", "AKTAU-MKR-99", ROWS) == city
    assert median_for("2026-12-10", None, ROWS) == city
    assert median_for("2027-01-05", "AKTAU-MKR-29A", ROWS)[0] == 200_000


def test_catalogue_build_counts_each_complex_once_and_needs_enough_complexes():
    rows = [{"complex": name, "address": address, "price_from_kzt_m2": price, "accessed": "2026-12-04"} for name, address, price in (
        ("A", "мкрн 14", "100"), ("a", "14-й микрорайон", "300"), ("B", "14 мкрн", "400"), ("C", "мкрн 14", "500"),
        ("D", "мкрн 15", "100"), ("E", "15 мкрн", "100"), ("F", "Теплый пляж", "900"))]
    built = district_rows(rows)
    assert [(r["district_id"], r["median_kzt_m2"], r["observations"], r["month"]) for r in built] == [("AKTAU-MKR-14", 400, 3, "2026-12")]
    assert MIN_COMPLEXES == 3


def test_published_district_rows_match_the_catalogue_file():
    with open(ROOT / "data" / "sources" / "newbuild_prices_aktau.csv", encoding="utf-8", newline="") as handle:
        expected = district_rows(list(csv.DictReader(handle)))
    with open(ROOT / "data" / "market_prices.csv", encoding="utf-8", newline="") as handle:
        published = [r for r in csv.DictReader(handle) if r["district_id"].startswith("AKTAU-MKR-")]
    assert [(r["district_id"], int(r["median_kzt_m2"]), int(r["observations"])) for r in published] == \
           [(r["district_id"], r["median_kzt_m2"], r["observations"]) for r in expected]
    assert len(published) == 10
