"""Satellite check of construction plots: python3 tools/satellite_watch.py   (about 5 minutes, needs internet, no key)

For every plot in data/sources/complex_locations.csv: Sentinel-2 L2A scenes of each autumn (SEASON, cloud cover under 5%)
are cut to a 640 m square around the plot and merged into one median picture per autumn. The oldest and newest autumn are
compared year by year on the 200 m plot square (adal/satellite.py); the result is the last year, the history shows when
the plot changed. As a self-check the two halves of the newest autumn are compared too: a low control makes the result unclear.
Writes data/satellite.json (scene ids, dates, SHA-384 of every crop and composite, scores) and web/assets/sat/*.png.
Rerun after each autumn. Anyone can repeat it: the scenes are public and the crop rule is fixed.
"""
import csv
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adal import satellite  # noqa: E402

LOCATIONS = ROOT / "data" / "sources" / "complex_locations.csv"
TARGET = ROOT / "data" / "satellite.json"
IMAGES = ROOT / "web" / "assets" / "sat"
SEASON = ("08-15", "10-20")          # late summer to mid autumn: dry, clear, the sun still high enough for short shadows
YEARS = 3
PER_SEASON = 4
CITY = (43.66, 51.16)


def seasons(today: date) -> dict[int, list[dict]]:
    """Clearest scenes of each of the last YEARS autumns that have at least two clear scenes."""
    found = satellite.scenes(*CITY, f"{today.year - YEARS}-{SEASON[0]}", today.isoformat())
    by_year: dict[int, list[dict]] = {}
    for scene in found:
        if SEASON[0] <= scene["date"][5:] <= SEASON[1]:
            by_year.setdefault(int(scene["date"][:4]), []).append(scene)
    picked = {year: sorted(sorted(items, key=lambda s: s["cloud"])[:PER_SEASON], key=lambda s: s["date"]) for year, items in by_year.items()}
    return {year: items for year, items in sorted(picked.items()) if len(items) >= 2}


def plot_record(row: dict, by_year: dict[int, list[dict]]) -> dict:
    lat, lon = float(row["lat"]), float(row["lon"])
    autumns, composites = [], {}
    for year, scenes in by_year.items():
        crops = [satellite.crop(scene, lat, lon) for scene in scenes]
        merged = satellite.composite(crops)
        composites[year] = (crops, merged)
        image = f"{row['complex_id']}-{year}.png"
        (IMAGES / image).write_bytes(satellite.png(merged))
        autumns.append({"year": year, "image": f"/assets/sat/{image}", "composite_sha384": satellite.fingerprint(merged),
                        "scenes": [{"id": s["id"], "date": s["date"], "cloud": s["cloud"], "crop_sha384": satellite.fingerprint(c)}
                                   for s, c in zip(scenes, crops)]})
    history = satellite.steps({year: merged for year, (_, merged) in composites.items()})
    newest = composites[max(composites)][0]
    half = len(newest) // 2
    control = satellite.similarity(satellite.composite(newest[:half]), satellite.composite(newest[half:]))
    last = history[-1]
    return {"lat": lat, "lon": lon, "location_source": row["source_url"], "location_note": row["note"], "accessed": row["accessed"],
            "compared": [last["from"], last["to"]], "score": last["score"], "control": control,
            "verdict": satellite.verdict(last["score"], control), "steps": history, "autumns": autumns}


def main() -> None:
    IMAGES.mkdir(parents=True, exist_ok=True)
    by_year = seasons(date.today())
    if len(by_year) < 2:
        raise SystemExit("fewer than two clear autumns found: nothing to compare")
    with open(LOCATIONS, encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    plots = {}
    for row in rows:
        try:
            plots[row["complex_id"]] = plot_record(row, by_year)
        except (OSError, ValueError) as error:          # one unreachable scene must not lose the other plots
            print(f"{row['complex_id']}: skipped, {error}", file=sys.stderr)
            continue
        p = plots[row["complex_id"]]
        print(f"{row['complex_id']:18} " + "  ".join(f"{h['from']}→{h['to']}: {h['score']:.2f}" for h in p["steps"]) + f"  control={p['control']:.2f}  {p['verdict']}")
    TARGET.write_text(json.dumps({
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "Copernicus Sentinel-2 L2A (ESA), true colour, 10 m; Earth Search STAC (Element 84) and the public AWS archive",
        "licence": "Copernicus Sentinel data, free and open (contains modified Copernicus Sentinel data)",
        "method": {"crop_px": satellite.CROP, "plot_half_px": satellite.PLOT, "season": list(SEASON), "per_season": PER_SEASON,
                   "changed_below": satellite.CHANGED_BELOW, "same_from": satellite.SAME_FROM, "control_from": satellite.CONTROL_FROM,
                   "rule": "crop = CROP x CROP pixels of TCI.tif centred on the plot (UTM of lat/lon, floor to pixel, minus CROP/2); "
                           "composite = per-pixel, per-channel median_low of the season's crops; score = Pearson correlation of "
                           "brightness 0.299R+0.587G+0.114B on the central (2*plot_half_px+1)^2 square, consecutive autumns"},
        "plots": plots}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
