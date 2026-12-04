"""Build the brief's data files (section 5.1, 6.2) from data/sources/: python3 tools/build_dataset.py

Inputs (data/sources/):
  real_train.jsonl      28 real public posts the rules were first written on, with author labels
  real_val.jsonl        27 real public posts collected later by the radar (duplicates of the train posts removed)
  synthetic.jsonl       hand-written synthetic listings (source = "synthetic"), each with its split and gold label
  registry_demo.csv     teaching registry records DEMO-C1..C6 (like DEMO-R1 in the brief) used only by synthetic listings
  market_prices_demo.csv a teaching district DEMO-D1 with the 400 000 ₸/m² median from Appendix A

Outputs:
  data/listings_train.jsonl, data/listings_val.jsonl   listing fields of the brief (5.1) plus lang and channel
  data/labels_train.jsonl, data/labels_val.jsonl       gold labels per listing_id
  data/registry_eval.csv, data/market_prices_eval.csv  the real files plus the teaching rows, for runs on these listings
  docs/val_freeze.json                                 SHA-256 of the validation files and the class counts

data/registry.csv and data/market_prices.csv stay real-only: the website and the bot never see teaching rows.
"""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SOURCES = DATA / "sources"
LISTING_FIELDS = ("listing_id", "source", "date", "text", "price_kzt", "area_m2", "address_raw", "district_id", "lang", "channel")
LABEL_FIELDS = ("match_status", "complex_id", "flags", "risk", "price_kind")


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def listing(row: dict) -> dict:
    return {field: row.get(field) for field in LISTING_FIELDS}


def label(row: dict) -> dict:
    gold = {field: row["gold"].get(field) for field in LABEL_FIELDS if field in row["gold"]}
    extra = {key: row[key] for key in ("case", "label_note", "needs_review", "url", "date_note") if row.get(key)}
    return {"listing_id": row["listing_id"], "source": row["source"], **gold, **extra}


def merge_csv(real: Path, demo: Path, out: Path) -> None:
    real_rows = list(csv.reader(real.open(encoding="utf-8", newline="")))
    demo_rows = list(csv.reader(demo.open(encoding="utf-8", newline="")))
    if real_rows[0] != demo_rows[0]:
        raise SystemExit(f"{demo.name}: header differs from {real.name}")
    with out.open("w", encoding="utf-8", newline="") as handle:
        csv.writer(handle).writerows(real_rows + demo_rows[1:])


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def counts(rows: list[dict]) -> dict:
    flags = Counter(flag for row in rows for flag in row["gold"]["flags"])
    return {"listings": len(rows), "source": dict(Counter(r["source"] for r in rows)), "lang": dict(Counter(r["lang"] for r in rows)),
            "risk": dict(Counter(r["gold"]["risk"] for r in rows)), "flags": dict(sorted(flags.items()))}


def main() -> None:
    synthetic = read_jsonl(SOURCES / "synthetic.jsonl")
    splits = {
        "train": read_jsonl(SOURCES / "real_train.jsonl") + [r for r in synthetic if r["split"] == "train"],
        "val": read_jsonl(SOURCES / "real_val.jsonl") + [r for r in synthetic if r["split"] == "val"],
    }
    ids = [r["listing_id"] for rows in splits.values() for r in rows]
    if len(ids) != len(set(ids)):
        raise SystemExit("duplicate listing_id across splits")
    for name, rows in splits.items():
        write_jsonl(DATA / f"listings_{name}.jsonl", [listing(r) for r in rows])
        write_jsonl(DATA / f"labels_{name}.jsonl", [label(r) for r in rows])
    merge_csv(DATA / "registry.csv", SOURCES / "registry_demo.csv", DATA / "registry_eval.csv")
    merge_csv(DATA / "market_prices.csv", SOURCES / "market_prices_demo.csv", DATA / "market_prices_eval.csv")
    every = splits["train"] + splits["val"]
    freeze = {
        "rule": "The validation split is fixed before any rule or model change and is not used to tune rules, prompts or the model.",
        "sha256": {name: sha256(DATA / name) for name in ("listings_val.jsonl", "labels_val.jsonl")},
        "train": counts(splits["train"]), "val": counts(splits["val"]), "all": counts(every),
        "kk_or_mixed_share": round(sum(1 for r in every if r["lang"] in ("kk", "mixed")) / len(every), 3),
    }
    (ROOT / "docs" / "val_freeze.json").write_text(json.dumps(freeze, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: freeze[k] for k in ("all", "kk_or_mixed_share")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
