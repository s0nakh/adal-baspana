"""Pack the web service for Hugging Face Spaces (Docker): python3 tools/build_space.py -> build/space/ and build/adal-baspana-space.zip

Upload the contents of build/space/ to a new Space (SDK: Docker) in the browser, or push them with git.
Optional Space secrets: KAZLLM_API_KEY (answers by the model), SPECIALIST_PIN (own specialist code), SOLANA_SEED_HEX (server-side signing).
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "space"
FRONT = """---
title: Adal Baspana
emoji: 🏢
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# Adal Baspana

Dossier on every residential complex of Aktau: ad text → permit registry → risk traffic light → verbatim quotes. Team ZeroLatency, AI Hackathon 2026.
Specialist code (demo): 123.
"""


def main() -> None:
    shutil.rmtree(OUT.parent, ignore_errors=True)
    OUT.mkdir(parents=True)
    for name in ("adal", "schemas", "web"):
        shutil.copytree(ROOT / name, OUT / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "static_api.js"))
    (OUT / "data").mkdir()
    for path in (ROOT / "data").iterdir():
        if path.is_file() and path.name not in ("audit.jsonl", "unknown_queue.json"):
            shutil.copy(path, OUT / "data" / path.name)
    shutil.copy(ROOT / "Dockerfile.web", OUT / "Dockerfile")
    (OUT / "README.md").write_text(FRONT, encoding="utf-8")
    archive = shutil.make_archive(str(OUT.parent / "adal-baspana-space"), "zip", OUT)
    print(f"{archive}")


if __name__ == "__main__":
    main()
