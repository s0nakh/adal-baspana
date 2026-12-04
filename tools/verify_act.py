"""Verify an evidence act without our server: python3 tools/verify_act.py act.html [--public-key docs/act_signing_key.pub]

The specialist's cabinet has a "Check act" button that runs the same checks on the server. This command exists for anyone
who must not depend on our server (a court, a prosecutor, the developer): it needs only this repository and Python.
Checks and prints each result:
  1. the manifest equals SHA-384 over the record fingerprints listed in the act;
  2. the act file is unchanged: SHA-384 of everything except the signature block equals the signed value (risk, flags,
     quotes, links and dates are covered; acts signed before 04.12.2026 in format v2 have no such hash);
  3. the act's key_id equals the published public key;
  4. the ML-DSA-65 signature over the manifest and the file hash is valid for that key.
Exit code 0 only when all of them hold. Standard library plus the vendored ML-DSA in adal/_vendor/.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adal.act import UnsignedActError, verify_page  # noqa: E402
from adal.pqsign import PUBLIC_KEY_FILE, published_key  # noqa: E402

LABELS = {"manifest": "manifest = SHA-384 of the record fingerprints",
          "content": "the act file is unchanged (SHA-384 of everything except the signature block)",
          "key": "key_id matches the published public key",
          "signature": "ML-DSA-65 signature is valid"}


def check(page: str, public_key: bytes) -> list[tuple[str, bool]]:
    result = verify_page(page, public_key)
    return [(LABELS[name], ok) for name, ok in result["checks"].items()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("act", type=Path)
    parser.add_argument("--public-key", type=Path, default=PUBLIC_KEY_FILE)
    args = parser.parse_args()
    public_key = published_key(args.public_key)
    if not public_key:
        raise SystemExit(f"public key not found: {args.public_key}")
    try:
        results = check(args.act.read_text(encoding="utf-8"), public_key)
    except UnsignedActError as error:
        raise SystemExit(str(error)) from error
    for name, ok in results:
        print(f"{'OK  ' if ok else 'FAIL'} {name}")
    if len(results) == 3:
        print("note: act format v2, the signature covers the record fingerprints but not the visible text of the act")
    return 0 if all(ok for _, ok in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
