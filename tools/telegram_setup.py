"""Connect the Telegram bot to the live site (run once after creating the bot in @BotFather):

    python3 tools/telegram_setup.py

Reads TELEGRAM_BOT_TOKEN from .env (never printed), points the webhook at the live site with a secret header, sets the bot's
description and commands. Then deploy with tools/deploy_vercel.py so the server knows the token too.
"""
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from adal.telegram_bot import API, SITE, webhook_secret  # noqa: E402


def env_token() -> str:
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() == "TELEGRAM_BOT_TOKEN" and value.strip() and not value.strip().startswith("<"):
            return value.strip()
    sys.exit("TELEGRAM_BOT_TOKEN is missing in .env")


def call(token: str, method: str, payload: dict) -> dict:
    request = urllib.request.Request(f"{API}/bot{token}/{method}", data=json.dumps(payload).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read())


def main() -> None:
    token = env_token()
    me = call(token, "getMe", {})["result"]
    call(token, "setWebhook", {"url": SITE + "/api/telegram", "secret_token": webhook_secret(token),
                               "allowed_updates": ["message", "edited_message"], "drop_pending_updates": True})
    call(token, "setMyDescription", {"description": "Проверка ЖК Актау перед покупкой: перешлите текст объявления или скриншот — "
                                                     "отвечу, есть ли разрешение и что спросить у продавца. RU · KK."})
    call(token, "setMyShortDescription", {"short_description": "Проверка ЖК Актау перед покупкой квартиры"})
    call(token, "setMyCommands", {"commands": [{"command": "start", "description": "Как пользоваться"}]})
    info = call(token, "getWebhookInfo", {})["result"]
    print(f"bot @{me['username']}: webhook {'ok' if info.get('url') else 'missing'}, pending {info.get('pending_update_count', 0)}")


if __name__ == "__main__":
    main()
