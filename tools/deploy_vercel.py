"""Deploy the full server as a Vercel serverless function (free Hobby plan); secrets come from .env and are never printed.

    python3 tools/deploy_vercel.py

Builds build/vercel/ (api/index.py, adal/, data/, web/, schemas/, vercel.json; the pages and assets also at the root for the CDN), creates the project if needed, sets the
environment variables, deploys with the Vercel CLI and prints the address. The Netlify site then proxies to it (tools/build_proxy.py).
"""
import json
import os
import secrets
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "vercel"
PROJECT = "adal-baspana"
API = "https://api.vercel.com"
LOCAL_ONLY = {"audit.jsonl", "unknown_queue.json", "uploads.json", "signal_drafts.json", "specialist_chats.json"}


def env() -> dict:
    values = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() and not key.startswith("#"):
            values[key.strip()] = value.strip()
    return values


def real(value: str | None) -> bool:
    return bool(value) and not set(value) <= set(".") and not value.startswith("<")


def call(method: str, path: str, token: str, payload: dict | None = None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(payload).encode() if payload is not None else None,
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            return response.status, json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b"{}")


def build() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    ignore = shutil.ignore_patterns("__pycache__", ".DS_Store", "*.tmp", *LOCAL_ONLY)
    for folder in ("api", "adal", "data", "web", "schemas"):
        shutil.copytree(ROOT / folder, OUT / folder, ignore=ignore)
    (OUT / "docs").mkdir()
    shutil.copy(ROOT / "docs" / "act_signing_key.pub", OUT / "docs" / "act_signing_key.pub")   # public key for "Check act"
    shutil.copy(ROOT / "vercel.json", OUT / "vercel.json")
    # the pages and assets also go to the output root: Vercel serves them from its CDN before any rewrite reaches the function
    for page in ("index.html", "specialist.html"):
        shutil.copy(ROOT / "web" / page, OUT / page)
    shutil.copytree(ROOT / "web" / "assets", OUT / "assets", ignore=ignore)
    (OUT / "requirements.txt").write_text("# standard library only\n", encoding="utf-8")


def main() -> None:
    values = env()
    token = values.get("VERCEL_TOKEN", "")
    if not real(token):
        sys.exit("VERCEL_TOKEN is missing in .env")
    status, project = call("GET", f"/v9/projects/{PROJECT}", token)
    if status == 404:
        status, project = call("POST", "/v11/projects", token, {"name": PROJECT})
    if status not in (200, 201):
        sys.exit(f"project: http {status} {project.get('error', {}).get('message', '')}")
    print(f"project {PROJECT}: ok")

    variables = {"SPECIALIST_PIN": values.get("SPECIALIST_PIN") or "123", "HF_DATASET": "s0nakh/adal-baspana-state",
                 "SESSION_SECRET": secrets.token_hex(32), "CRON_SECRET": secrets.token_hex(24), "ALEM_CHAT_MODEL": values.get("ALEM_CHAT_MODEL") or "alemllm"}
    for key in ("HF_TOKEN", "KAZLLM_API_KEY", "ALEM_CHAT_API_KEY", "ALEM_EMBED_API_KEY", "ALEM_RERANK_API_KEY", "ALEM_OCR_API_KEY", "ALEM_STT_API_KEY", "TELEGRAM_BOT_TOKEN", "ACT_SIGNING_SEED"):
        if real(values.get(key)):
            variables[key] = values[key]
    key_file = ROOT / ".solana" / "devnet.key"
    if key_file.exists():
        variables["SOLANA_SEED_HEX"] = key_file.read_text().strip()
    for key, value in variables.items():
        status, body = call("POST", f"/v10/projects/{project['id']}/env?upsert=true", token,
                            {"key": key, "value": value, "type": "encrypted", "target": ["production"]})
        if status not in (200, 201):
            sys.exit(f"env {key}: http {status} {body.get('error', {}).get('message', '')}")
    print("environment:", ", ".join(sorted(variables)))

    build()
    (OUT / ".vercel").mkdir()
    (OUT / ".vercel" / "project.json").write_text(json.dumps({"projectId": project["id"], "orgId": project["accountId"]}), encoding="utf-8")
    result = subprocess.run(["npx", "-y", "vercel@latest", "deploy", "--prod", "--yes", "--token", token], cwd=OUT,
                            capture_output=True, text=True, timeout=600, env={**os.environ, "VERCEL_TELEMETRY_DISABLED": "1"})
    output = (result.stdout + result.stderr).replace(token, "***")
    if result.returncode != 0:
        sys.exit("deploy failed:\n" + output[-2000:])
    print(output.strip().splitlines()[-1])
    print("site:", next((line.split()[-1] for line in output.splitlines() if "Aliased" in line), "see output"))


if __name__ == "__main__":
    main()
