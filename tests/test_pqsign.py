"""Post-quantum signature of the evidence act: ML-DSA-65 against NIST ACVP vectors, the signed act, offline verification."""
import hashlib
import json
from pathlib import Path

import pytest

from adal import pqsign
from adal._vendor.dilithium_py.ml_dsa import ML_DSA_65
from adal.act import build, fingerprint, manifest
from tools.verify_act import check

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "mldsa65_acvp.json").read_text(encoding="utf-8"))
SEED = bytes(range(32))
ENTRY = {"title": "ЖК Тест", "text": "ЖК Тест: бронь 500 000 тг", "url": "https://example.org/p/1", "fetched_at": "2026-12-04T10:00:00+00:00",
         "prediction": {"risk": "red", "flags": ["early_booking"], "evidence": [{"type": "text", "flag": "early_booking", "quote": "бронь 500 000 тг"}]}}
sha384 = lambda raw: hashlib.sha384(raw).hexdigest()


@pytest.mark.parametrize("case", FIXTURE["keyGen"], ids=lambda c: f"tc{c['tcId']}")
def test_keygen_matches_nist_vectors(case):
    public_key, secret_key = ML_DSA_65.key_derive(bytes.fromhex(case["seed"]))
    assert (sha384(public_key), sha384(secret_key)) == (case["pk_sha384"], case["sk_sha384"])


def test_deterministic_signature_matches_nist_vector():
    case = FIXTURE["sigGen"]
    signature = ML_DSA_65.sign(bytes.fromhex(case["sk"]), bytes.fromhex(case["message"]), ctx=bytes.fromhex(case["context"]), deterministic=True)
    assert sha384(signature) == case["signature_sha384"]


@pytest.mark.parametrize("case", FIXTURE["sigVer"], ids=lambda c: f"tc{c['tcId']}")
def test_verification_matches_nist_vectors(case):
    got = ML_DSA_65.verify(bytes.fromhex(case["pk"]), bytes.fromhex(case["message"]), bytes.fromhex(case["signature"]), ctx=bytes.fromhex(case["context"]))
    assert got is case["testPassed"]


def test_manifest_signature_verifies_and_binds_the_manifest():
    root = manifest([fingerprint(ENTRY["text"])])
    signed = pqsign.sign_manifest(root, SEED)
    public_key = pqsign.keypair(SEED)[0]
    assert signed["algorithm"] == "ML-DSA-65" and len(root) == 96
    assert pqsign.verify_manifest(root, signed["signature"], public_key)
    assert not pqsign.verify_manifest(manifest([fingerprint("другой текст")]), signed["signature"], public_key)
    assert not pqsign.verify_manifest(root, signed["signature"], pqsign.keypair(bytes(32))[0])
    assert not pqsign.verify_manifest(root, "not base64!", public_key)


def test_signed_act_passes_offline_verification_and_tampering_fails():
    root = manifest([fingerprint(ENTRY["text"])])
    page = build([ENTRY], [], "ru", signature=pqsign.sign_manifest(root, SEED))
    public_key = pqsign.keypair(SEED)[0]
    assert "ML-DSA-65" in page and "Постквантовая подпись" in page
    assert all(ok for _, ok in check(page, public_key))
    tampered = page.replace(fingerprint(ENTRY["text"]), fingerprint("подменённый текст"))
    assert not all(ok for _, ok in check(tampered, public_key))
    assert not check(page, pqsign.keypair(bytes(32))[0])[1][1]   # another key: key_id differs


def test_act_without_key_or_for_another_manifest_has_no_signature_block():
    root = manifest([fingerprint(ENTRY["text"])])
    assert "adal-act" not in build([ENTRY], [], "kk")
    assert "adal-act" not in build([ENTRY], [], "ru", signature=pqsign.sign_manifest("0" * 96, SEED))
    assert "Басқарманың постквантты қолтаңбасы" in build([ENTRY], [], "kk", signature=pqsign.sign_manifest(root, SEED))


def test_seed_is_validated_and_read_only_from_the_environment(monkeypatch):
    monkeypatch.delenv(pqsign.SEED_ENV, raising=False)
    assert pqsign.sign_if_configured("0" * 96) is None
    monkeypatch.setenv(pqsign.SEED_ENV, "abc")
    with pytest.raises(pqsign.SigningKeyError):
        pqsign.sign_if_configured("0" * 96)
    monkeypatch.setenv(pqsign.SEED_ENV, SEED.hex())
    assert pqsign.sign_if_configured("0" * 96)["key_id"] == pqsign.key_id(pqsign.keypair(SEED)[0])
