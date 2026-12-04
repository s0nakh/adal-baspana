"""The map of promises: every complex on our own satellite picture of Aktau, with what the system knows about it right now.

data/map.json (tools/build_map.py) gives the picture and where each complex is. Here each point gets, from live data:
the registry basis, the ads in the feed and the payment schemes they promise, residents' reports, the satellite result.
The level is a plain rule, so a specialist can explain why a point is red:
  red    no permit in the registry AND something is happening: ads, residents' reports or changes on the satellite pictures
  yellow no permit and nothing else yet, or ads with booking / low price / a direct installment plan
  green  in the registry with a permit, a guarantee or a finished house, and nothing above
  grey   in an open catalogue but not in the registry (a candidate for the registry)
"""
import json
from datetime import date
from pathlib import Path

MAP = Path(__file__).resolve().parent.parent / "data" / "map.json"
SCHEMES = ("early_booking", "price_anomaly", "direct_installment", "share_scheme", "preliminary_contract")
NO_BASIS = ("confirmed_absent",)


def load_map(path: Path = MAP) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _signals(items: list[dict]) -> dict[str, dict]:
    """Per registry complex: ads, promised schemes and residents' reports, from the specialist's feed."""
    out: dict[str, dict] = {}
    for item in items:
        prediction = item.get("prediction") or {}
        cid = prediction.get("complex_id")
        if not cid:
            continue
        row = out.setdefault(cid, {"ads": 0, "schemes": {}, "residents": 0})
        row["ads"] += 1
        for flag in prediction.get("flags", []):
            if flag in SCHEMES:
                row["schemes"][flag] = row["schemes"].get(flag, 0) + 1
        row["residents"] += item.get("resident_reports", 0) + ((item.get("reports") or 1) if item.get("kind") == "signal" else 0)
    return out


def level(basis: str | None, ads: int, schemes: dict, residents: int, satellite: str | None) -> str:
    if basis is None:
        return "grey"
    active = ads > 0 or residents > 0 or satellite == "changed"
    if basis in NO_BASIS:
        return "red" if active else "yellow"
    return "yellow" if schemes else "green"


def view(base: dict, registry: list, items: list[dict], plots: dict) -> dict:
    """The map for the specialist's cabinet: picture, points with their level and reasons, the hottest first in the list."""
    if not base.get("points"):
        return {}
    today = date.today()
    by_id = {c.complex_id: c for c in registry if c.valid_on(today)}   # the current version of each
    found = _signals(items)
    points = []
    for point in base["points"]:
        cid = point.get("complex_id")
        known = by_id.get(cid)
        row = found.get(cid, {"ads": 0, "schemes": {}, "residents": 0})
        sat = (plots.get(cid) or {}).get("verdict")
        basis = known.basis_status if known else None
        points.append({"complex_id": cid, "name": point["name"], "xy": point["xy"], "source": point.get("source"),
                       "basis": basis, "stage": known.construction_status if known else None, "address": known.address if known else point.get("address"),
                       "ads": row["ads"], "schemes": row["schemes"], "residents": row["residents"], "satellite": sat,
                       "level": level(basis, row["ads"], row["schemes"], row["residents"], sat)})
    rank = {"red": 0, "yellow": 1, "green": 2, "grey": 3}
    points.sort(key=lambda p: (rank[p["level"]], -(p["ads"] + 2 * p["residents"] + 2 * (p["satellite"] == "changed")), p["name"]))
    return {"picture": base["picture"], "points": points, "outside": base.get("outside", []),
            "counts": {k: sum(1 for p in points if p["level"] == k) for k in rank}}
