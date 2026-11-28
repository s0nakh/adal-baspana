"""Metrics exactly as the brief defines them, plus the mandatory keyword baseline on the same texts.

F1 = 2TP / (2TP + FP + FN); weighted risk F1 = (2*F1_red + F1_yellow + F1_green + F1_insufficient + F1_not_applicable) / 6.
A class with no gold and no predicted examples has undefined F1; we report the brief's formula with 0 for it and a
renormalised value over the defined classes, and say which classes are undefined.
"""
import json
from pathlib import Path

from adal.extract import RULES
from adal.match import load_registry
from adal.pipeline import check, public_prediction

DATA = Path(__file__).resolve().parent.parent / "data"
FLAGS = ("no_permit", "unknown_object", "preliminary_contract", "early_booking", "direct_installment", "share_scheme",
         "developer_mismatch", "price_anomaly", "completed")
RISKS = ("red", "yellow", "green", "insufficient_data", "not_applicable")
WEIGHTS = {"red": 2, "yellow": 1, "green": 1, "insufficient_data": 1, "not_applicable": 1}


def f1(tp: int, fp: int, fn: int):
    denom = 2 * tp + fp + fn
    return None if denom == 0 else 2 * tp / denom


def _read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def gold_rows() -> list[dict]:
    listings = {r["listing_id"]: r for r in _read(DATA / "listings_val.jsonl")}
    rows = []
    for label in _read(DATA / "labels_proposed.jsonl"):
        flags = set(label["flags_proposed"])
        status = "matched" if label["complex_id"] else ("not_found" if "unknown_object" in flags else "insufficient_data")
        rows.append({**listings[label["listing_id"]], "gold": {"match_status": status, "complex_id": label["complex_id"], "flags": flags, "risk": label["risk_proposed"]}})
    return rows


def system_predictions(rows: list[dict]) -> dict[str, dict]:
    registry = load_registry()
    return {r["listing_id"]: public_prediction(check(r["text"], listing_id=r["listing_id"], published_at=r["date"], registry=registry)) for r in rows}


def baseline_predictions(rows: list[dict]) -> dict[str, dict]:
    """Keywords only: no registry, no dates. Any payment-scheme keyword means red, otherwise green."""
    out = {}
    for r in rows:
        flags = [flag for flag, pattern in RULES.items() if pattern.search(r["text"])]
        out[r["listing_id"]] = {"match_status": "insufficient_data", "complex_id": None, "flags": flags, "risk": "red" if flags else "green"}
    return out


def compute(rows: list[dict], preds: dict[str, dict]) -> dict:
    n = len(rows)
    match_ok = sum(1 for r in rows if preds[r["listing_id"]]["match_status"] == r["gold"]["match_status"] and preds[r["listing_id"]]["complex_id"] == r["gold"]["complex_id"])
    tp = sum(1 for r in rows if r["gold"]["risk"] == "red" and preds[r["listing_id"]]["risk"] == "red")
    fn = sum(1 for r in rows if r["gold"]["risk"] == "red" and preds[r["listing_id"]]["risk"] != "red")
    fp = sum(1 for r in rows if r["gold"]["risk"] != "red" and preds[r["listing_id"]]["risk"] == "red")
    tn = sum(1 for r in rows if r["gold"]["risk"] != "red" and preds[r["listing_id"]]["risk"] != "red")
    flag_f1 = {}
    for flag in FLAGS:
        t = sum(1 for r in rows if flag in r["gold"]["flags"] and flag in preds[r["listing_id"]]["flags"])
        p = sum(1 for r in rows if flag not in r["gold"]["flags"] and flag in preds[r["listing_id"]]["flags"])
        m = sum(1 for r in rows if flag in r["gold"]["flags"] and flag not in preds[r["listing_id"]]["flags"])
        flag_f1[flag] = f1(t, p, m)
    defined = [v for v in flag_f1.values() if v is not None]
    risk_f1 = {}
    for risk in RISKS:
        t = sum(1 for r in rows if r["gold"]["risk"] == risk and preds[r["listing_id"]]["risk"] == risk)
        p = sum(1 for r in rows if r["gold"]["risk"] != risk and preds[r["listing_id"]]["risk"] == risk)
        m = sum(1 for r in rows if r["gold"]["risk"] == risk and preds[r["listing_id"]]["risk"] != risk)
        risk_f1[risk] = f1(t, p, m)
    known = {k: v for k, v in risk_f1.items() if v is not None}
    return {"n": n, "match_accuracy": round(match_ok / n, 3) if n else None,
            "recall_red": round(tp / (tp + fn), 3) if tp + fn else None, "fpr_red": round(fp / (fp + tn), 3) if fp + tn else None,
            "macro_f1_flags_defined": round(sum(defined) / len(defined), 3) if defined else None, "flags_defined": len(defined),
            "flags_undefined": [k for k, v in flag_f1.items() if v is None], "flag_f1": {k: (round(v, 3) if v is not None else None) for k, v in flag_f1.items()},
            "risk_weighted_f1_brief": round(sum(WEIGHTS[k] * v for k, v in known.items()) / 6, 3),
            "risk_weighted_f1_renormalised": round(sum(WEIGHTS[k] * v for k, v in known.items()) / sum(WEIGHTS[k] for k in known), 3) if known else None,
            "risk_f1": {k: (round(v, 3) if v is not None else None) for k, v in risk_f1.items()}, "risk_undefined": [k for k, v in risk_f1.items() if v is None],
            "gold_risk_counts": {k: sum(1 for r in rows if r["gold"]["risk"] == k) for k in RISKS}}


def run() -> dict:
    rows = gold_rows()
    system, baseline = system_predictions(rows), baseline_predictions(rows)
    kk = [r for r in rows if r["lang"] in ("kk", "mixed")]
    report = {"validation": "28 real texts, labels by the author; rules were written on the same texts, so this is in-sample",
              "system": {"all": compute(rows, system), "kk_and_mixed": compute(kk, system)},
              "keyword_baseline": {"all": compute(rows, baseline), "kk_and_mixed": compute(kk, baseline)}}
    (DATA.parent / "docs" / "metrics.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
