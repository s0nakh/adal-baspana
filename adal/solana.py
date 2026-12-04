"""Anchoring an act's manifest fingerprint on Solana with the Memo program: a public, independent timestamp.

Standard library only: a pure-Python Ed25519 (RFC 8032), base58 and the legacy transaction format. Only a hash goes on chain
(memo "adal:v2:<sha384>"; older acts carry "adal:v1:<sha256>"), never text. Devnet is free; mainnet costs the 5,000 lamport signature fee (a fraction of a cent).
The signing key stays in a git-ignored local file (SOLANA_KEY_FILE, default .solana/devnet.key).
"""
import base64
import hashlib
import json
import os
import urllib.request
from pathlib import Path

P = 2**255 - 19
D = -121665 * pow(121666, P - 2, P) % P
Q = 2**252 + 27742317777372353535851937790883648493
SQRT_M1 = pow(2, (P - 1) // 4, P)
MEMO_PROGRAM = "MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr"
ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
RPC = {"devnet": "https://api.devnet.solana.com", "mainnet": "https://api.mainnet-beta.solana.com"}
MEMO_PREFIX = "adal:v2:"
LEGACY_PREFIX = "adal:v1:"   # acts anchored before the switch to SHA-384
LEGACY_HASH_HEX = 64
AIRDROP_LAMPORTS = 100_000_000
MIN_BALANCE = 10_000
KEY_FILE = Path(os.environ.get("SOLANA_KEY_FILE", Path(__file__).resolve().parent.parent / ".solana" / "devnet.key"))


def _inv(x: int) -> int:
    return pow(x, P - 2, P)


def _recover_x(y: int, sign: int) -> int:
    x2 = (y * y - 1) * _inv(D * y * y + 1) % P
    x = pow(x2, (P + 3) // 8, P)
    if (x * x - x2) % P:
        x = x * SQRT_M1 % P
    return P - x if (x & 1) != sign else x


_GY = 4 * _inv(5) % P
_GX = _recover_x(_GY, 0)
G = (_GX, _GY, 1, _GX * _GY % P)


def _add(a: tuple, b: tuple) -> tuple:
    A, B = (a[1] - a[0]) * (b[1] - b[0]) % P, (a[1] + a[0]) * (b[1] + b[0]) % P
    C, E = 2 * a[3] * b[3] * D % P, 2 * a[2] * b[2] % P
    e, f, g, h = B - A, E - C, E + C, B + A
    return (e * f % P, g * h % P, f * g % P, e * h % P)


def _mul(s: int, point: tuple) -> tuple:
    result = (0, 1, 1, 0)
    while s:
        if s & 1:
            result = _add(result, point)
        point = _add(point, point)
        s >>= 1
    return result


def _compress(point: tuple) -> bytes:
    zinv = _inv(point[2])
    x, y = point[0] * zinv % P, point[1] * zinv % P
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _expand(seed: bytes) -> tuple[int, bytes]:
    digest = hashlib.sha512(seed).digest()
    return (int.from_bytes(digest[:32], "little") & ((1 << 254) - 8)) | (1 << 254), digest[32:]


def public_key(seed: bytes) -> bytes:
    return _compress(_mul(_expand(seed)[0], G))


def sign(seed: bytes, message: bytes) -> bytes:
    a, prefix = _expand(seed)
    pub = _compress(_mul(a, G))
    r = int.from_bytes(hashlib.sha512(prefix + message).digest(), "little") % Q
    r_enc = _compress(_mul(r, G))
    h = int.from_bytes(hashlib.sha512(r_enc + pub + message).digest(), "little") % Q
    return r_enc + int.to_bytes((r + h * a) % Q, 32, "little")


def b58encode(raw: bytes) -> str:
    number, out = int.from_bytes(raw, "big"), ""
    while number:
        number, rem = divmod(number, 58)
        out = ALPHABET[rem] + out
    return "1" * (len(raw) - len(raw.lstrip(b"\0"))) + out


def b58decode(text: str) -> bytes:
    number = 0
    for char in text:
        number = number * 58 + ALPHABET.index(char)
    body = number.to_bytes((number.bit_length() + 7) // 8, "big")
    return b"\0" * (len(text) - len(text.lstrip("1"))) + body


def _short_vec(n: int) -> bytes:
    out = bytearray()
    while True:
        byte, n = n & 0x7F, n >> 7
        out.append(byte | (0x80 if n else 0))
        if not n:
            return bytes(out)


def memo_transaction(seed: bytes, blockhash: str, memo: str) -> bytes:
    """Legacy transaction: one signature, one Memo instruction signed by the fee payer."""
    payer, program, data = public_key(seed), b58decode(MEMO_PROGRAM), memo.encode("utf-8")
    message = (bytes([1, 0, 1]) + _short_vec(2) + payer + program + b58decode(blockhash)
               + _short_vec(1) + bytes([1]) + _short_vec(1) + bytes([0]) + _short_vec(len(data)) + data)
    return _short_vec(1) + sign(seed, message) + message


def rpc(cluster: str, method: str, params: list, timeout: int = 30):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    request = urllib.request.Request(RPC[cluster], data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.loads(response.read().decode())
    if "error" in data:
        raise RuntimeError(data["error"].get("message", "rpc error"))
    return data["result"]


def load_seed() -> bytes:
    if os.environ.get("SOLANA_SEED_HEX"):  # hosting secret: lets a server sign without a key file
        return bytes.fromhex(os.environ["SOLANA_SEED_HEX"].strip())
    if KEY_FILE.exists():
        return bytes.fromhex(KEY_FILE.read_text().strip())
    KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    seed = os.urandom(32)
    KEY_FILE.write_text(seed.hex())
    KEY_FILE.chmod(0o600)
    return seed


def anchor(manifest_hash: str, cluster: str = "devnet") -> dict:
    """Write the manifest fingerprint on chain; returns the signature and an explorer link."""
    seed = load_seed()
    address = b58encode(public_key(seed))
    if cluster == "devnet" and rpc(cluster, "getBalance", [address])["value"] < MIN_BALANCE:
        try:
            rpc(cluster, "requestAirdrop", [address, AIRDROP_LAMPORTS])
        except Exception as error:  # the public RPC airdrop is often switched off (HTTP 410) or rate limited
            raise RuntimeError(f"fee payer {address} has no devnet SOL; get free test SOL at https://faucet.solana.com ({error})") from error
        for _ in range(20):
            if rpc(cluster, "getBalance", [address])["value"] >= MIN_BALANCE:
                break
            import time
            time.sleep(1.5)
    blockhash = rpc(cluster, "getLatestBlockhash", [{"commitment": "finalized"}])["value"]["blockhash"]
    memo = MEMO_PREFIX + manifest_hash
    signature = rpc(cluster, "sendTransaction", [base64.b64encode(memo_transaction(seed, blockhash, memo)).decode(), {"encoding": "base64"}])
    suffix = "" if cluster == "mainnet" else f"?cluster={cluster}"
    return {"signature": signature, "cluster": cluster, "memo": memo, "payer": address, "explorer": f"https://explorer.solana.com/tx/{signature}{suffix}"}


def verify(signature: str, manifest_hash: str, cluster: str = "devnet") -> bool:
    """True when the confirmed transaction carries exactly this manifest fingerprint in a Memo instruction."""
    tx = rpc(cluster, "getTransaction", [signature, {"encoding": "json", "maxSupportedTransactionVersion": 0, "commitment": "confirmed"}])
    if not tx:
        return False
    prefix = LEGACY_PREFIX if len(manifest_hash) == LEGACY_HASH_HEX else MEMO_PREFIX
    return any(prefix + manifest_hash in line for line in tx.get("meta", {}).get("logMessages", []))
