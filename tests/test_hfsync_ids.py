"""The state store is read by comparing file ids, so only files that changed are downloaded."""
import hashlib
import subprocess

from adal import hfsync


def test_blob_id_is_the_git_object_id(tmp_path):
    target = tmp_path / "feed.json"
    target.write_bytes(b'{"items": []}\n')
    git = subprocess.run(["git", "hash-object", str(target)], capture_output=True, text=True, check=True).stdout.strip()
    assert hfsync._blob_id(target.read_bytes()) == git


def test_a_file_is_fetched_only_when_its_id_differs(tmp_path):
    target = tmp_path / "audit.jsonl"
    assert not hfsync._same(target, "blob", "0" * 40)                       # missing locally
    target.write_bytes(b"line\n")
    assert hfsync._same(target, "blob", hfsync._blob_id(b"line\n"))
    assert not hfsync._same(target, "blob", hfsync._blob_id(b"other\n"))
    assert hfsync._same(target, "lfs", hashlib.sha256(b"line\n").hexdigest())
