"""Metrics on the held-out radar set (data/heldout_feed.jsonl) with the brief's formulas: python3 tools/heldout_eval.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adal.match import load_registry  # noqa: E402
from adal.metrics_tz import baseline_predictions, compute  # noqa: E402
from adal.pipeline import check, public_prediction  # noqa: E402


def main() -> None:
    rows = [json.loads(line) for line in (ROOT / "data" / "heldout_feed.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    registry = load_registry()
    preds = {r["listing_id"]: public_prediction(check(r["text"], listing_id=r["listing_id"], registry=registry)) for r in rows}
    result = {"system": compute(rows, preds), "baseline": compute(rows, baseline_predictions(rows))}
    (ROOT / "docs" / "metrics_heldout.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: {m: v[m] for m in ("n", "match_accuracy", "recall_red", "fpr_red", "macro_f1_flags_defined", "risk_weighted_f1_brief")} for k, v in result.items()}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
