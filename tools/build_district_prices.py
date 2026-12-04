"""Add microdistrict medians to data/market_prices.csv: python3 tools/build_district_prices.py

Input: data/sources/newbuild_prices_aktau.csv, the developers' starting prices per m2 of Aktau new-build complexes as listed in
public catalogues (kapster.kz, korter.kz; robots.txt allows these pages), one row per complex and source, with the date read.
Method: a complex listed in both catalogues counts once, at the median of its prices; a microdistrict gets a row when at least
MIN_COMPLEXES complexes are priced there. The value is a median of starting ("от") prices, so it sits below the real median and
the 0.75 threshold of price_anomaly becomes stricter, not looser: a missed anomaly is possible, a false one less so.
Rows are dated by the month the catalogues were read. By the brief's rule (12 full months before the listing month) they apply
to listings from the following month on; until then the city median is used. Rerun monthly to build the series.
"""
import csv
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adal.signals import microdistrict_id  # noqa: E402

SOURCE = ROOT / "data" / "sources" / "newbuild_prices_aktau.csv"
TARGET = ROOT / "data" / "market_prices.csv"
MIN_COMPLEXES = 3
PREFIX = "AKTAU-MKR-"


def complex_prices(rows: list[dict]) -> dict[tuple[str, str], list[int]]:
    """(microdistrict, complex) -> its prices from every catalogue; rows without a microdistrict are left out."""
    found = defaultdict(list)
    for row in rows:
        district = microdistrict_id(row["address"])
        if district:
            found[(district, row["complex"].strip().lower())].append(int(row["price_from_kzt_m2"]))
    return found


def district_rows(rows: list[dict]) -> list[dict]:
    by_district = defaultdict(list)
    for (district, _), prices in complex_prices(rows).items():
        by_district[district].append(statistics.median(prices))
    accessed = max(row["accessed"] for row in rows)
    method = ("медиана стартовых цен застройщиков за м² по ЖК микрорайона (каталоги новостроек kapster.kz и korter.kz, "
              f"прочитано {accessed}; исходные строки: data/sources/newbuild_prices_aktau.csv)")
    return [{"district_id": district, "month": accessed[:7], "median_kzt_m2": round(statistics.median(values)),
             "observation_period": accessed, "observations": len(values), "source_or_method": method}
            for district, values in sorted(by_district.items()) if len(values) >= MIN_COMPLEXES]


def main() -> None:
    with open(SOURCE, encoding="utf-8", newline="") as handle:
        source = list(csv.DictReader(handle))
    with open(TARGET, encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fields, kept = reader.fieldnames, [r for r in reader if not r["district_id"].startswith(PREFIX)]
    added = district_rows(source)
    with open(TARGET, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(kept + added)
    for row in added:
        print(f"{row['district_id']:16} {row['median_kzt_m2']:>9,} ₸/м²  ЖК: {row['observations']}")


if __name__ == "__main__":
    main()
