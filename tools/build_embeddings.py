"""Precompute Embedder vectors of the assistant corpus (RU and KK) into data/embeddings.json, so a cold server start makes
one Embedder call (the question) instead of embedding every passage. Needs ALEM_EMBED_API_KEY in .env.

    python3 tools/build_embeddings.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from adal.assistant import VECTOR_FILE, _vectors, secret  # noqa: E402
from adal.match import load_registry  # noqa: E402
from adal.predict import load_env  # noqa: E402
from adal.qa import corpus  # noqa: E402

load_env()
key = secret("ALEM_EMBED_API_KEY")
if not key:
    sys.exit("ALEM_EMBED_API_KEY is missing")
texts = [p.title + ". " + p.text for lang in ("ru", "kk") for p in corpus(lang, load_registry())]
vectors = _vectors(texts, key)
VECTOR_FILE.write_text(json.dumps(dict(zip(texts, vectors))), encoding="utf-8")
print(f"{len(texts)} passages -> {VECTOR_FILE.relative_to(ROOT)} ({VECTOR_FILE.stat().st_size // 1024} KB)")
