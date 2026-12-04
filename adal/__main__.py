"""`python -m adal check|validate|metrics` (the brief's `adal check --listings ... --registry ... --prices ... --out ...`)."""
import argparse
import re
import json
import sys
from pathlib import Path

from adal.evidence import validate_evidence
from adal.llm import LlmConfig
from adal.match import load_registry
from adal.pipeline import check, listing_kwargs, public_prediction
from adal.predict import load_env
from adal.signals import read_prices


def _rows(path: str):
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                yield json.loads(line)


def cmd_check(args) -> int:
    load_env()
    registry = load_registry(Path(args.registry))
    prices = read_prices(args.prices) if args.prices else None
    if prices is not None:
        print(f"prices: {len(prices)} rows, districts: {', '.join(sorted({r[2] for r in prices})) or '-'}", file=sys.stderr)
    config = LlmConfig.from_env() if args.llm else None
    count = 0
    with open(args.out, "w", encoding="utf-8") as out:
        for number, row in enumerate(_rows(args.listings), 1):
            text = row.get("text") or ""
            if not isinstance(text, str):
                text = str(text)
            try:
                prediction = check(text, registry=registry, llm=config, prices=prices, **listing_kwargs(row))
            except ValueError as error:  # e.g. a malformed date: still one prediction per listing
                print(f"line {number}: {error}; checked without the date", file=sys.stderr)
                prediction = check(text, registry=registry, llm=config, prices=prices, **{**listing_kwargs(row), "published_at": None})
            out.write(json.dumps(public_prediction(prediction), ensure_ascii=False) + "\n")
            count += 1
    print(f"{count} predictions -> {args.out}", file=sys.stderr)
    return 0


SCHEMA = json.loads((Path(__file__).resolve().parent.parent / "schemas" / "prediction.schema.json").read_text(encoding="utf-8"))


def _schema_problems(pred: dict) -> list[str]:
    """Required keys, no extra keys, enums and unique flags of schemas/prediction.schema.json (no external dependency)."""
    props, out = SCHEMA["properties"], []
    out += [f"missing {k}" for k in SCHEMA.get("required", []) if k not in pred]
    out += [f"unexpected {k}" for k in pred if k not in props]
    for key, spec in props.items():
        if key in pred and "enum" in spec and pred[key] not in spec["enum"]:
            out.append(f"{key}={pred[key]!r} not in enum")
    flags = pred.get("flags", [])
    allowed = props["flags"]["items"]["enum"]
    out += [f"unknown flag {f}" for f in flags if f not in allowed] + (["duplicate flags"] if len(set(flags)) != len(flags) else [])
    return out


def _registry_problems(registry) -> list[str]:
    """Every real record needs a link to its source; teaching records (DEMO-*) are marked 'synthetic:' instead."""
    out = []
    for item in registry:
        if not re.search(r"https?://", item.source_ref) and "synthetic:" not in item.source_ref:
            out.append(f"{item.complex_id}: source_ref has no link")
        if item.valid_to and item.valid_to <= item.valid_from:
            out.append(f"{item.complex_id}: valid_to <= valid_from")
    return out


def cmd_validate(args) -> int:
    rows = list(_rows(args.listings))
    texts = {str(r["listing_id"]): r["text"] for r in rows}
    preds = list(_rows(args.predictions))
    problems = [f"{len(preds)} predictions for {len(rows)} listings"] if len(preds) != len(rows) else []
    problems += [f"listing {lid}: no prediction" for lid in set(texts) - {str(p["listing_id"]) for p in preds}]
    registry = load_registry(Path(args.registry)) if args.registry else load_registry()
    registry_ids = {c.complex_id for c in registry}
    for pred in preds:
        lid = pred.get("listing_id")
        problems += [f"{lid}: {p}" for p in _schema_problems(pred)]
        problems += [f"{lid}: {p}" for p in validate_evidence(texts.get(str(lid), ""), pred.get("evidence", []))]
        if pred.get("complex_id") and pred["complex_id"] not in registry_ids:
            problems.append(f"{lid}: complex_id {pred['complex_id']} is not in the registry")
    problems += _registry_problems(registry)
    for line in problems:
        print(line)
    print("validation:", "OK" if not problems else f"{len(problems)} problems", f"({len(preds)} predictions, schema, quotes, registry links and dates)")
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="adal")
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check")
    c.add_argument("--listings", required=True), c.add_argument("--registry", required=True)
    c.add_argument("--prices"), c.add_argument("--out", required=True), c.add_argument("--llm", action="store_true")
    v = sub.add_parser("validate")
    v.add_argument("--listings", required=True), v.add_argument("--predictions", required=True), v.add_argument("--registry")
    args = parser.parse_args(argv)
    return {"check": cmd_check, "validate": cmd_validate}[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
