"""Historical: built the radar post set (now data/sources/real_val.jsonl after removing the 28 training posts it contained): the 55 public Instagram posts collected by the radar AFTER the rules were written.

Gold labels were assigned by reading each text blind to the system output (annotator: Claude Code, not an independent human):
the complex named in the text (registry id, none, or 'unknown' for a named complex that is not in the registry) and the payment
schemes the text itself offers. match_status, flags and risk are then derived with the brief's ladder (adal.risk.assess).
Annotation rules: early_booking = the text offers or opens booking; direct_installment = instalments, a first-payment percentage
or a hashtag for them; preliminary_contract/share_scheme = named contract types; an office merely called "sales" is not a flag.
"""
import json
from pathlib import Path

from adal.match import load_registry
from adal.risk import assess

ROOT = Path(__file__).resolve().parent.parent
# index in feed order -> (complex id | None | "unknown", set of scheme flags)
EB, DI = "early_booking", "direct_installment"
LABELS = {
    0: ("AKT-AQTAS-HILLS", {DI}), 1: ("AKT-CENTRIUM", {DI}), 2: ("AKT-SK-TOWERS", {EB}), 3: ("AKT-AQTAS-HILLS", {DI}), 4: ("AKT-ESG-PLAZA", {EB}),
    5: ("AKT-NOYA", {DI}), 6: ("AKT-ESG-PLAZA", {EB}), 7: ("AKT-RICH-HOUSE", {DI}), 8: ("AKT-AQTAS-HILLS", {DI}), 9: ("AKT-BATYS-PARK", {DI}),
    10: ("AKT-RICH-HOUSE", {DI}), 11: ("AKT-ESG-PLAZA", set()), 12: ("AKT-YRYS", set()), 13: ("AKT-TERRA-NOVA", set()), 14: ("AKT-MUNARA", set()),
    15: ("AKT-CENTRIUM", set()), 16: ("AKT-ESG-PLAZA", set()), 17: ("AKT-RICH-HOUSE", set()), 18: ("AKT-NOYA", set()), 19: ("AKT-BATYS-PARK", set()),
    20: ("AKT-PARK-SIDE", set()), 21: ("AKT-YRYS", set()), 22: ("AKT-PARK-SIDE", set()), 23: ("AKT-BATYS-PARK", set()), 24: ("AKT-CENTRIUM", set()),
    25: ("AKT-BATYS-PARK", set()), 26: ("AKT-TERRA-NOVA", set()), 27: ("AKT-YRYS", set()), 28: ("AKT-NOYA", set()), 29: ("AKT-RICH-HOUSE", set()),
    30: ("AKT-ESG-PLAZA", set()), 31: ("AKT-NOYA", set()), 32: ("AKT-AQTAS-HILLS", set()), 33: ("AKT-TERRA-NOVA", set()), 34: ("AKT-BATYS-PARK", set()),
    35: ("AKT-ESG-PLAZA", set()), 36: ("AKT-PARK-SIDE", set()), 37: ("AKT-BATYS-PARK", set()), 38: ("AKT-MUNARA", set()), 39: ("AKT-AKBOSAGA", set()),
    40: (None, set()), 41: ("AKT-TARAS", set()), 42: ("AKT-TARAS", {DI}), 43: ("AKT-TARAS", {EB}), 44: ("AKT-MUNARA", {EB}), 45: (None, set()),
    46: ("AKT-TARAS", set()), 47: ("AKT-MUNARA", {EB}), 48: ("AKT-RICH-HOUSE", set()), 49: ("AKT-NOYA", set()), 50: ("AKT-SAMAL-PARK", set()),
    51: (None, set()), 52: ("unknown", set()), 53: ("AKT-AKBOSAGA", set()), 54: ("AKT-AKBOSAGA", set()),
}


# price per m2 stated or derived (total / area) by the annotator; price_anomaly follows the brief's rule against the city median
PRICES = {0: 360000, 11: 300000, 12: 498611, 14: 135135, 18: 250000, 31: 250000, 34: 181031, 35: 300000, 37: 199000, 38: 242000,
          39: 241071, 40: 136364, 45: 260000, 53: 361111, 54: 321429}
MEDIAN = 468761  # AKTAU-CITY, median of the 12 full months before 2026-11 (brief), adal.signals.median_for


def main() -> None:
    registry = {c.complex_id: c for c in load_registry()}
    posts = [i for i in json.loads((ROOT / "data" / "feed.json").read_text(encoding="utf-8"))["items"] if i["kind"] == "social"]
    assert len(posts) == len(LABELS), (len(posts), len(LABELS))
    rows = []
    for index, post in enumerate(posts):
        cid, schemes = LABELS[index]
        item = registry.get(cid) if cid not in (None, "unknown") else None
        status = "matched" if item else ("not_found" if cid == "unknown" else "insufficient_data")
        result = assess(match_status=status, construction_status=item.construction_status if item else "unknown", basis_status=item.basis_status if item else "unknown",
                        text_flags=frozenset(schemes), developer_mismatch=False,
                        price_anomaly=index in PRICES and PRICES[index] * 4 < 3 * MEDIAN)
        rows.append({"listing_id": post["id"], "source": "social", "date": None, "text": post["text"], "url": post.get("url", ""),
                     "gold": {"match_status": status, "complex_id": item.complex_id if item else None, "flags": sorted(result.flags), "risk": result.risk}})
    out = ROOT / "data" / "heldout_feed.jsonl"
    out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    print(f"{len(rows)} rows -> {out}")


if __name__ == "__main__":
    main()
