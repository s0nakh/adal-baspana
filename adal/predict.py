"""Batch prediction: `python -m adal.predict --input data/listings.jsonl --output predictions.jsonl`."""
import argparse
import json
import os
import sys
from pathlib import Path

from adal.llm import LlmConfig
from adal.match import load_registry
from adal.pipeline import check


def load_env(path: Path = Path(".env")) -> None:
    """Minimal .env reader so the key never has to be exported by hand."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() and not key.startswith("#"):
            os.environ.setdefault(key.strip(), value.strip())


def public(prediction: dict) -> dict:
    return {k: v for k, v in prediction.items() if not k.startswith("_")}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check listings against the permit registry.")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--llm", action="store_true", help="use KazLLM in addition to rules (needs a key)")
    args = parser.parse_args(argv)

    load_env()
    config = LlmConfig.from_env() if args.llm else None
    registry = load_registry()
    count = 0
    with open(args.input, encoding="utf-8") as src, open(args.output, "w", encoding="utf-8") as dst:
        for line in src:
            if not line.strip():
                continue
            row = json.loads(line)
            prediction = check(row["text"], listing_id=row["listing_id"], published_at=row.get("date") or row.get("published_at"),
                               registry=registry, llm=config)
            dst.write(json.dumps(public(prediction), ensure_ascii=False) + "\n")
            count += 1
    print(f"{count} predictions -> {args.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
