"""Verify an evidence act offline: python3 tools/verify_act.py act.html [--public-key docs/act_signing_key.pub]

Checks three things and prints each result:
  1. the manifest equals SHA-384 over the record fingerprints listed in the act;
  2. the act's key_id equals the published public key;
  3. the ML-DSA-65 signature over the manifest is valid for that key.
Exit code 0 only when all three hold. Standard library plus the vendored ML-DSA in adal/_vendor/.
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adal.act import manifest  # noqa: E402
from adal.pqsign import PUBLIC_KEY_FILE, key_id, published_key, verify_manifest  # noqa: E402

BLOCK = re.compile(r'<script type="application/json" id="adal-act">(.*?)</script>', re.DOTALL)


def read_block(page: str) -> dict:
    match = BLOCK.search(page)
    if not match:
        raise SystemExit("no signature block in this act: it was issued without a signing key")
    return json.loads(html.unescape(match.group(1)).replace("<\\/", "</"))


def check(page: str, public_key: bytes) -> list[tuple[str, bool]]:
    data = read_block(page)
    root = data.get("manifest", "")
    return [
        ("manifest = SHA-384 of the record fingerprints", manifest(data.get("records", [])) == root),
        ("key_id matches the published public key", data.get("key_id") == key_id(public_key)),
        (f"{data.get('algorithm', '?')} signature is valid", verify_manifest(root, data.get("signature", ""), public_key)),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("act", type=Path)
    parser.add_argument("--public-key", type=Path, default=PUBLIC_KEY_FILE)
    args = parser.parse_args()
    public_key = published_key(args.public_key)
    if not public_key:
        raise SystemExit(f"public key not found: {args.public_key}")
    results = check(args.act.read_text(encoding="utf-8"), public_key)
    for name, ok in results:
        print(f"{'OK  ' if ok else 'FAIL'} {name}")
    return 0 if all(ok for _, ok in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
