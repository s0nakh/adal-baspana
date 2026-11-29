"""Add price_anomaly to the gold labels of the 28 texts by the brief's rule (price per m2 < 0.75 * median), then re-derive risk.

The price per m2 is the one the annotator recorded (price_per_m2_kzt, total / area); for five texts that state the price per m2
explicitly and had no recorded value, that stated price is used. Median: official city-level average for the listing month.
Run once: python3 tools/apply_price_labels.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adal.match import load_registry  # noqa: E402
from adal.price import is_price_anomaly  # noqa: E402
from adal.risk import PAYMENT_SCHEMES, assess  # noqa: E402
from adal.signals import median_for  # noqa: E402

STATED = {"AKT-R-003": 260000, "AKT-R-014": 300000, "AKT-R-019": 199000, "AKT-R-023": 250000, "AKT-R-024": 250000}
TODAY = "2026-11-28"


def main() -> None:
    registry = {c.complex_id: c for c in load_registry()}
    listings = {r["listing_id"]: r for r in map(json.loads, (ROOT / "data" / "listings_val.jsonl").read_text(encoding="utf-8").splitlines()) if r}
    path = ROOT / "data" / "labels_proposed.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    for row in rows:
        price = row.get("price_per_m2_kzt") or STATED.get(row["listing_id"])
        date = listings[row["listing_id"]].get("date") or TODAY
        median = median_for(date)
        anomaly = bool(price and median and is_price_anomaly(price, 1, median[0]))
        item = registry.get(row["complex_id"]) if row["complex_id"] else None
        in_period = bool(item) and item.valid_on(__import__("datetime").date.fromisoformat(date))
        status = "matched" if item else ("not_found" if "unknown_object" in row["flags_proposed"] else "insufficient_data")
        schemes = frozenset(f for f in row["flags_proposed"] if f in PAYMENT_SCHEMES)
        result = assess(match_status=status, construction_status=item.construction_status if item and in_period else "unknown",
                        basis_status=item.basis_status if item and in_period else "unknown", text_flags=schemes,
                        developer_mismatch="developer_mismatch" in row["flags_proposed"], price_anomaly=anomaly)
        row["flags_proposed"], row["risk_proposed"] = list(result.flags), result.risk
        if price and not row.get("price_per_m2_kzt"):
            row["price_per_m2_kzt"] = price
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    print(f"{len(rows)} labels updated")


if __name__ == "__main__":
    main()
