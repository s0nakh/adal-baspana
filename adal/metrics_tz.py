"""Metrics exactly as the brief defines them (section 10), on the frozen split: python3 -m adal.metrics_tz [--split val] [--llm]

F1 = 2TP / (2TP + FP + FN); weighted risk F1 = (2*F1_red + F1_yellow + F1_green + F1_insufficient + F1_not_applicable) / 6.
Every engine runs the same pipeline (registry, dates, risk ladder); only the text-flag extractor differs:
  keyword_baseline  the brief's mandatory baseline: payment-scheme keywords only, no registry and no dates
  rules             deterministic rules
  hybrid_llm        rules + verified LLM quotes (only with --llm and a key); an LLM flag needs an exact quote that passes the
                    rules' vocabulary gate, so the model can add a paraphrase but can never invent a scheme
Reported for all listings and separately for real, synthetic and kk/mixed texts, as the brief asks.
"""
import json
import sys
from pathlib import Path
from typing import Callable

from adal.extract import KEYWORDS, extract, extract_rules
from adal.llm import LlmConfig
from adal.match import load_registry
from adal.pipeline import check, listing_kwargs, public_prediction
from adal.signals import read_prices

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FLAGS = ("no_permit", "unknown_object", "preliminary_contract", "early_booking", "direct_installment", "share_scheme",
         "developer_mismatch", "price_anomaly", "completed")
RISKS = ("red", "yellow", "green", "insufficient_data", "not_applicable")
WEIGHTS = {"red": 2, "yellow": 1, "green": 1, "insufficient_data": 1, "not_applicable": 1}
Extractor = Callable[[str], dict[str, str]]


def f1(tp: int, fp: int, fn: int) -> float | None:
    denom = 2 * tp + fp + fn
    return None if denom == 0 else 2 * tp / denom


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def gold_rows(split: str) -> list[dict]:
    labels = {r["listing_id"]: r for r in read_jsonl(DATA / f"labels_{split}.jsonl")}
    return [{**row, "gold": labels[row["listing_id"]]} for row in read_jsonl(DATA / f"listings_{split}.jsonl")]


def predict(rows: list[dict], extractor: Extractor) -> dict[str, dict]:
    registry = load_registry(DATA / "registry_eval.csv")
    prices = read_prices(DATA / "market_prices_eval.csv")
    return {r["listing_id"]: public_prediction(check(r["text"], registry=registry, prices=prices, flags_override=extractor(r["text"]),
                                                     **listing_kwargs(r))) for r in rows}


def baseline_predictions(rows: list[dict]) -> dict[str, dict]:
    """Keywords only: no registry, no dates. Any payment-scheme keyword means red, otherwise green."""
    out = {}
    for r in rows:
        flags = [flag for flag, pattern in KEYWORDS.items() if pattern.search(r["text"])]
        out[r["listing_id"]] = {"match_status": "insufficient_data", "complex_id": None, "flags": flags,
                                "risk": "red" if flags else "green", "price_kind": "unknown"}
    return out


def _class_f1(rows: list[dict], preds: dict, has_gold: Callable, has_pred: Callable) -> float | None:
    tp = sum(1 for r in rows if has_gold(r) and has_pred(preds[r["listing_id"]]))
    fp = sum(1 for r in rows if not has_gold(r) and has_pred(preds[r["listing_id"]]))
    fn = sum(1 for r in rows if has_gold(r) and not has_pred(preds[r["listing_id"]]))
    return f1(tp, fp, fn)


def _round(value: float | None) -> float | None:
    return None if value is None else round(value, 3)


def _share(hits: int, total: int) -> float | None:
    return _round(hits / total) if total else None


def compute(rows: list[dict], preds: dict[str, dict]) -> dict:
    if not rows:
        return {"n": 0}
    pred = {r["listing_id"]: preds[r["listing_id"]] for r in rows}
    red_gold = [r for r in rows if r["gold"]["risk"] == "red"]
    not_red = [r for r in rows if r["gold"]["risk"] != "red"]
    priced = [r for r in rows if r["gold"].get("price_kind")]
    flag_f1 = {flag: _class_f1(rows, preds, lambda r, f=flag: f in r["gold"]["flags"], lambda p, f=flag: f in p["flags"]) for flag in FLAGS}
    risk_f1 = {risk: _class_f1(rows, preds, lambda r, k=risk: r["gold"]["risk"] == k, lambda p, k=risk: p["risk"] == k) for risk in RISKS}
    defined = [v for v in flag_f1.values() if v is not None]
    return {
        "n": len(rows),
        "match_accuracy": _share(sum(1 for r in rows if pred[r["listing_id"]]["match_status"] == r["gold"]["match_status"]
                                     and pred[r["listing_id"]]["complex_id"] == r["gold"]["complex_id"]), len(rows)),
        "recall_red": _share(sum(1 for r in red_gold if pred[r["listing_id"]]["risk"] == "red"), len(red_gold)),
        "fpr_red": _share(sum(1 for r in not_red if pred[r["listing_id"]]["risk"] == "red"), len(not_red)),
        "macro_f1_flags": _round(sum(defined) / len(defined)) if defined else None,
        "flags_defined": len(defined),
        "risk_weighted_f1": _round(sum(WEIGHTS[k] * (v or 0) for k, v in risk_f1.items()) / 6),
        "risk_accuracy": _share(sum(1 for r in rows if pred[r["listing_id"]]["risk"] == r["gold"]["risk"]), len(rows)),
        "price_kind_accuracy": _share(sum(1 for r in priced if pred[r["listing_id"]].get("price_kind") == r["gold"]["price_kind"]), len(priced)),
        "flag_f1": {k: _round(v) for k, v in flag_f1.items()},
        "risk_f1": {k: _round(v) for k, v in risk_f1.items()},
    }


def subsets(rows: list[dict]) -> dict[str, list[dict]]:
    return {"all": rows, "real": [r for r in rows if r["source"] == "real"], "synthetic": [r for r in rows if r["source"] == "synthetic"],
            "kk_and_mixed": [r for r in rows if r.get("lang") in ("kk", "mixed")]}


def engines(use_llm: bool) -> dict[str, Extractor]:
    found: dict[str, Extractor] = {"rules": extract_rules}
    config = LlmConfig.from_env() if use_llm else None
    if config and config.api_key:
        found["hybrid_llm"] = lambda text: extract(text, config)[0]
    return found


def errors(rows: list[dict], preds: dict[str, dict], limit: int = 15) -> list[dict]:
    """Listings where the risk level differs from the gold label: material for the error analysis in the README."""
    wrong = [r for r in rows if preds[r["listing_id"]]["risk"] != r["gold"]["risk"]]
    return [{"listing_id": r["listing_id"], "source": r["source"], "gold": r["gold"]["risk"], "predicted": preds[r["listing_id"]]["risk"],
             "gold_flags": r["gold"]["flags"], "predicted_flags": preds[r["listing_id"]]["flags"], "text": r["text"][:160]} for r in wrong[:limit]]


def run(split: str = "val", use_llm: bool = False, out: Path | None = None) -> dict:
    rows = gold_rows(split)
    predictions = {"keyword_baseline": baseline_predictions(rows)}
    predictions.update({name: predict(rows, extractor) for name, extractor in engines(use_llm).items()})
    best = list(predictions)[-1]
    report = {
        "split": split,
        "note": "val is frozen (docs/val_freeze.json) and never used to tune rules or prompts",
        "engines": {name: {part: compute(sub, preds) for part, sub in subsets(rows).items()} for name, preds in predictions.items()},
        "errors": {"engine": best, "listings": errors(rows, predictions[best])},
    }
    target = out or ROOT / "docs" / f"metrics_{split}.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def summary(report: dict) -> str:
    keys = ("match_accuracy", "recall_red", "fpr_red", "macro_f1_flags", "risk_weighted_f1")
    lines = [f"{'engine':<18}{'part':<14}" + "".join(f"{k:>17}" for k in keys)]
    for name, parts in report["engines"].items():
        for part, values in parts.items():
            lines.append(f"{name:<18}{part:<14}" + "".join(f"{str(values.get(k)):>17}" for k in keys))
    return "\n".join(lines)


if __name__ == "__main__":
    split = sys.argv[sys.argv.index("--split") + 1] if "--split" in sys.argv else "val"
    if "--llm" in sys.argv:
        from adal.predict import load_env
        load_env()
    print(summary(run(split, use_llm="--llm" in sys.argv)))
