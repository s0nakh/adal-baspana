"""Create the ML-DSA-65 key (the operator's own; in the demo, the developer's, never a government body's) for signing evidence acts: python3 tools/make_act_key.py

Writes a fresh 32-byte seed as ACT_SIGNING_SEED to .env (git-ignored; never printed) and the public key to
docs/act_signing_key.pub (published, so anyone can verify acts). Refuses to overwrite an existing seed: replacing the key would
make every act signed so far unverifiable against the new published key. Pass --force only when the old key is compromised.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adal.pqsign import ALGORITHM, PUBLIC_KEY_FILE, SEED_BYTES, SEED_ENV, key_id, keypair, parse_seed  # noqa: E402

ENV_FILE = ROOT / ".env"


def existing_seed(env_text: str) -> str | None:
    for line in env_text.splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() == SEED_ENV and value.strip():
            return value.strip()
    return None


def write_public_key(public_key: bytes) -> None:
    hex_key = public_key.hex()
    rows = [hex_key[i:i + 96] for i in range(0, len(hex_key), 96)]
    header = [f"# {ALGORITHM} (NIST FIPS 204) public key of the Adal Baspana system (demo key of the developer, not a government key), used to verify evidence acts.",
              f"# key_id (SHA-384 of the key bytes): {key_id(public_key)}",
              "# Verify an act: python3 tools/verify_act.py act.html"]
    PUBLIC_KEY_FILE.write_text("\n".join(header + rows) + "\n", encoding="utf-8")


def main() -> None:
    env_text = ENV_FILE.read_text(encoding="utf-8") if ENV_FILE.exists() else ""
    current = existing_seed(env_text)
    if current and "--force" not in sys.argv:
        write_public_key(keypair(parse_seed(current))[0])   # re-publish the key that matches the seed in .env
        print(f"{SEED_ENV} already set in .env; public key re-written to {PUBLIC_KEY_FILE.relative_to(ROOT)}")
        return
    seed = os.urandom(SEED_BYTES)
    kept = [line for line in env_text.splitlines() if line.partition("=")[0].strip() != SEED_ENV]
    ENV_FILE.write_text("\n".join(kept + [f"{SEED_ENV}={seed.hex()}"]) + "\n", encoding="utf-8")
    public_key = keypair(seed)[0]
    write_public_key(public_key)
    print(f"new {ALGORITHM} key: seed saved to .env as {SEED_ENV}, public key in {PUBLIC_KEY_FILE.relative_to(ROOT)}, key_id {key_id(public_key)[:16]}…")


if __name__ == "__main__":
    main()
