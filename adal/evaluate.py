"""Honest evaluation: rules vs LLM-only (verified) vs hybrid, against the proposed labels.

Labels are the author's proposals checked against registry facts, not an independent gold set.
"""
import json
import sys
import time
from collections import Counter
from pathlib import Path

from adal.extract import SCHEME_FLAGS, extract_llm, extract_rules, gate
from adal.llm import LlmConfig, LlmUnavailable
from adal.match import load_registry
from adal.pipeline import check
from adal.predict import load_env

DATA = Path(__file__).resolve().parent.parent / "data"


def _read(name: str) -> list[dict]:
    return [json.loads(line) for line in (DATA / name).read_text(encoding="utf-8").splitlines() if line.strip()]


def _scores(pairs: list[tuple[set, set]]) -> dict:
    tp = sum(len(p & g) for p, g in pairs)
    fp = sum(len(p - g) for p, g in pairs)
    fn = sum(len(g - p) for p, g in pairs)
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": round(precision, 3), "recall": round(recall, 3), "f1": round(f1, 3), "tp": tp, "fp": fp, "fn": fn}


def evaluate(use_llm: bool) -> dict:
    listings, labels = _read("listings.jsonl"), {r["listing_id"]: r for r in _read("labels_proposed.jsonl")}
    registry = load_registry()
    config = LlmConfig.from_env() if use_llm else None
    engines: dict[str, dict] = {"rules": {}, "hybrid": {}}
    if use_llm and config and config.api_key:
        engines["llm"] = {}
        engines["llm_gated"] = {}
    rejected = Counter()
    service_errors = 0
    for row in listings:
        text = row["text"]
        rules = extract_rules(text)
        engines["rules"][row["listing_id"]] = rules
        if "llm" in engines:
            try:
                verified, bad = extract_llm(text, config)
            except LlmUnavailable:
                service_errors += 1
                verified, bad = {}, []
            rejected.update("dropped_by_verifier" for _ in bad)
            time.sleep(1.0)
            engines["llm"][row["listing_id"]] = verified
            engines["llm_gated"][row["listing_id"]] = {k: v for k, v in verified.items() if gate(k, v)}
            engines["hybrid"][row["listing_id"]] = {**engines["llm_gated"][row["listing_id"]], **rules}
        else:
            engines["hybrid"][row["listing_id"]] = rules

    report: dict = {"n": len(listings), "n_confident": sum(not l["needs_review"] for l in labels.values()),
                    "verifier_rejections": sum(rejected.values()), "llm_service_errors": service_errors, "engines": {}}
    for name, flags_by_id in engines.items():
        flag_pairs, risk_ok, risk_ok_conf = [], 0, 0
        for row in listings:
            lid = row["listing_id"]
            gold = labels[lid]
            gold_flags = {f for f in gold["flags_proposed"] if f in SCHEME_FLAGS}
            flag_pairs.append((set(flags_by_id[lid]) & set(SCHEME_FLAGS), gold_flags))
            pred = check(row["text"], listing_id=lid, published_at=row["published_at"], registry=registry,
                         flags_override=flags_by_id[lid])
            hit = pred["risk"] == gold["risk_proposed"]
            risk_ok += hit
            risk_ok_conf += hit and not gold["needs_review"]
        report["engines"][name] = {"scheme_flags": _scores(flag_pairs), "risk_accuracy": round(risk_ok / len(listings), 3),
                                   "risk_accuracy_confident": round(risk_ok_conf / max(1, report["n_confident"]), 3)}
    return report


def main() -> int:
    """Default: the brief's metrics (adal.metrics_tz). With --llm: the optional KazLLM experiment."""
    load_env()
    if "--llm" not in sys.argv:
        from adal.metrics_tz import run
        print(json.dumps(run(), ensure_ascii=False, indent=2))
        return 0
    report = evaluate(use_llm=True)
    out = Path(__file__).resolve().parent.parent / "docs" / "llm_experiment.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
