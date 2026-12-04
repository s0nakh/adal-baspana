"""Cost of the LLM step per 1000 listings, measured on real calls (brief 7.4): python3 tools/llm_cost.py [--split val]

Sends the hybrid prompt for every listing of the split to the configured model (key from .env), reads the token counts the
API itself reports in `usage`, and writes docs/llm_cost_{split}.json. The rules engine makes no API calls, so its cost is 0 ₸.

The tenge price depends on the tariff. Pass your contract tariff to get one number:
    python3 tools/llm_cost.py --tariff-in 500 --tariff-out 1500     # ₸ per 1 million input / output tokens
Without a tariff the report gives the token counts and a table for several example tariffs.
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adal import llm  # noqa: E402
from adal.extract import PROMPT  # noqa: E402
from adal.metrics_tz import gold_rows  # noqa: E402
from adal.predict import load_env  # noqa: E402

PER_LISTINGS = 1000
PER_TOKENS = 1_000_000
EXAMPLE_TARIFFS_KZT = (100, 500, 1000, 5000)   # ₸ per 1 million tokens, same for input and output; examples, not a quote


def measure(rows: list[dict], config: llm.LlmConfig) -> dict:
    usages: list[dict] = []
    seconds: list[float] = []

    def recording_transport(url: str, headers: dict, payload: dict, timeout_s: int) -> dict:
        started = time.monotonic()
        body = llm._http_post(url, headers, payload, timeout_s)
        seconds.append(time.monotonic() - started)
        usages.append(body.get("usage") or {})
        return body

    failures = 0
    for row in rows:
        try:
            llm.chat(config, [{"role": "user", "content": PROMPT + row["text"]}], transport=recording_transport)
        except llm.LlmUnavailable:
            failures += 1
    if not usages:
        raise SystemExit("no successful LLM calls: check the key in .env")
    calls = len(usages)
    prompt = sum(u.get("prompt_tokens", 0) for u in usages) / calls
    completion = sum(u.get("completion_tokens", 0) for u in usages) / calls
    return {"model": config.model, "listings": len(rows), "calls_ok": calls, "calls_failed": failures,
            "input_tokens_per_listing": round(prompt, 1), "output_tokens_per_listing": round(completion, 1),
            "input_tokens_per_1000": round(prompt * PER_LISTINGS), "output_tokens_per_1000": round(completion * PER_LISTINGS),
            "latency_avg_s": round(sum(seconds) / len(seconds), 2), "latency_max_s": round(max(seconds), 2)}


def cost_kzt(report: dict, tariff_in: float, tariff_out: float) -> float:
    return round((report["input_tokens_per_1000"] * tariff_in + report["output_tokens_per_1000"] * tariff_out) / PER_TOKENS, 1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--split", default="val")
    parser.add_argument("--tariff-in", type=float, help="₸ per 1 million input tokens")
    parser.add_argument("--tariff-out", type=float, help="₸ per 1 million output tokens")
    args = parser.parse_args()
    load_env(ROOT / ".env")
    config = llm.LlmConfig.from_env()
    if not config.api_key:
        raise SystemExit("no LLM key in .env: the cost can only be measured on real calls")
    report = measure(gold_rows(args.split), config)
    report["rules_only_kzt_per_1000"] = 0
    report["example_kzt_per_1000"] = {f"{t} ₸ per 1M tokens": cost_kzt(report, t, t) for t in EXAMPLE_TARIFFS_KZT}
    if args.tariff_in is not None and args.tariff_out is not None:
        report["tariff_kzt_per_1M"] = {"input": args.tariff_in, "output": args.tariff_out}
        report["kzt_per_1000"] = cost_kzt(report, args.tariff_in, args.tariff_out)
    (ROOT / "docs" / f"llm_cost_{args.split}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
