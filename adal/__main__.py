"""`python -m adal check|validate|metrics` (the brief's `adal check --listings ... --registry ... --prices ... --out ...`)."""
import argparse
import csv
import json
import sys
from pathlib import Path

from adal.evidence import validate_evidence
from adal.llm import LlmConfig
from adal.match import load_registry
from adal.pipeline import check, public_prediction
from adal.predict import load_env


def _rows(path: str):
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                yield json.loads(line)


def cmd_check(args) -> int:
    load_env()
    registry = load_registry(Path(args.registry))
    if args.prices:
        with open(args.prices, encoding="utf-8", newline="") as handle:
            prices = list(csv.DictReader(handle))
        print(f"prices: {len(prices)} rows loaded (city-level medians are reference only; price_anomaly needs district medians)", file=sys.stderr)
    config = LlmConfig.from_env() if args.llm else None
    count = 0
    with open(args.out, "w", encoding="utf-8") as out:
        for row in _rows(args.listings):
            prediction = check(row["text"], listing_id=str(row["listing_id"]), published_at=row.get("date") or row.get("published_at"), registry=registry, llm=config)
            out.write(json.dumps(public_prediction(prediction), ensure_ascii=False) + "\n")
            count += 1
    print(f"{count} predictions -> {args.out}", file=sys.stderr)
    return 0


def cmd_validate(args) -> int:
    texts = {str(r["listing_id"]): r["text"] for r in _rows(args.listings)}
    bad = 0
    for pred in _rows(args.predictions):
        for problem in validate_evidence(texts.get(pred["listing_id"], ""), pred["evidence"]):
            bad += 1
            print(f"{pred['listing_id']}: {problem}")
    print("evidence validation:", "OK" if not bad else f"{bad} problems")
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="adal")
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check")
    c.add_argument("--listings", required=True), c.add_argument("--registry", required=True)
    c.add_argument("--prices"), c.add_argument("--out", required=True), c.add_argument("--llm", action="store_true")
    v = sub.add_parser("validate")
    v.add_argument("--listings", required=True), v.add_argument("--predictions", required=True)
    args = parser.parse_args(argv)
    return {"check": cmd_check, "validate": cmd_validate}[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
