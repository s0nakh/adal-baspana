"""Post-quantum signature of an evidence act: ML-DSA-65 (NIST FIPS 204, security category 3).

The act's manifest (SHA-384 over the record fingerprints) is signed with the department's key, so anyone with the published
public key can check who issued the act and that it was not changed, and a quantum computer cannot forge the signature
(unlike Ed25519, which Solana still uses for the timestamp).

Implementation: dilithium-py 1.5.1 by Giacomo Pope (MIT), a pure-Python copy in adal/_vendor/, checked against the NIST ACVP
vectors for ML-DSA (keyGen, sigGen, sigVer); a sample of them runs in tests/test_pqsign.py. Pure Python is not constant time:
fine for signing acts on our own server, not for an HSM-grade key service.

The 32-byte key seed comes from ACT_SIGNING_SEED (64 hex characters) in the environment or .env; it never enters git.
The public key is published in docs/act_signing_key.pub. Create both with: python3 tools/make_act_key.py
"""
import base64
import hashlib
import os
from functools import lru_cache
from pathlib import Path

from adal._vendor.dilithium_py.ml_dsa import ML_DSA_65

ALGORITHM = "ML-DSA-65"
STANDARD = "NIST FIPS 204"
CONTEXT = b"adal-baspana:act:v2"
SEED_ENV = "ACT_SIGNING_SEED"
SEED_BYTES = 32
PUBLIC_KEY_FILE = Path(__file__).resolve().parent.parent / "docs" / "act_signing_key.pub"


class SigningKeyError(ValueError):
    """The configured seed is not 32 bytes of hex."""


def message(manifest_hash: str) -> bytes:
    """What is signed: the same string that goes on chain, so the signature and the timestamp name the same act."""
    return f"adal:v2:{manifest_hash}".encode("ascii")


def parse_seed(text: str) -> bytes:
    try:
        seed = bytes.fromhex(text.strip())
    except ValueError as error:
        raise SigningKeyError(f"{SEED_ENV} must be hex") from error
    if len(seed) != SEED_BYTES:
        raise SigningKeyError(f"{SEED_ENV} must be {SEED_BYTES} bytes ({2 * SEED_BYTES} hex characters), got {len(seed)}")
    return seed


def configured_seed() -> bytes | None:
    value = os.environ.get(SEED_ENV, "").strip()
    return parse_seed(value) if value else None


@lru_cache(maxsize=4)
def keypair(seed: bytes) -> tuple[bytes, bytes]:
    """(public key 1952 bytes, secret key 4032 bytes), derived deterministically from the seed (FIPS 204 ML-DSA.KeyGen_internal)."""
    return ML_DSA_65.key_derive(seed)


def key_id(public_key: bytes) -> str:
    """SHA-384 of the public key: short enough to print on the act and compare with docs/act_signing_key.pub."""
    return hashlib.sha384(public_key).hexdigest()


def sign_manifest(manifest_hash: str, seed: bytes) -> dict:
    public_key, secret_key = keypair(seed)
    signature = ML_DSA_65.sign(secret_key, message(manifest_hash), ctx=CONTEXT)   # hedged: fresh randomness from os.urandom
    return {"algorithm": ALGORITHM, "standard": STANDARD, "context": CONTEXT.decode(), "manifest": manifest_hash,
            "key_id": key_id(public_key), "signature": base64.b64encode(signature).decode("ascii")}


def verify_manifest(manifest_hash: str, signature_b64: str, public_key: bytes) -> bool:
    try:
        signature = base64.b64decode(signature_b64, validate=True)
    except ValueError:
        return False
    return ML_DSA_65.verify(public_key, message(manifest_hash), signature, ctx=CONTEXT)


def published_key(path: Path = PUBLIC_KEY_FILE) -> bytes | None:
    """The department's public key as published in the repository (hex, comment lines start with #)."""
    if not path.exists():
        return None
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]
    return bytes.fromhex("".join(lines)) if lines else None


def sign_if_configured(manifest_hash: str) -> dict | None:
    """Signature block for the act, or None when no key is configured (the act stays valid, just unsigned)."""
    seed = configured_seed()
    return sign_manifest(manifest_hash, seed) if seed else None
