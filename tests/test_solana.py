from adal.solana import MEMO_PROGRAM, b58decode, b58encode, memo_transaction, public_key, sign

SEED = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")


def test_ed25519_matches_rfc8032_vector_1():
    assert public_key(SEED).hex() == "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
    assert sign(SEED, b"").hex() == ("e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")


def test_base58_round_trip_and_known_program_id():
    assert len(b58decode(MEMO_PROGRAM)) == 32 and b58encode(b58decode(MEMO_PROGRAM)) == MEMO_PROGRAM
    assert b58encode(b"\0\0abc") == "11" + b58encode(b"abc")


def test_memo_transaction_layout():
    blockhash = b58encode(bytes(range(32)))
    tx = memo_transaction(SEED, blockhash, "adal:v1:" + "0" * 64)
    assert tx[0] == 1 and len(tx) == 242  # 1 + 64 signature + 3 header + 1 + 64 keys + 32 blockhash + 5 instruction bytes + 72 memo
    assert tx[-72:] == ("adal:v1:" + "0" * 64).encode()
