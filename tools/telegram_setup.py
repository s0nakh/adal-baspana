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
                               "allowed_updates": ["message", "edited_message", "callback_query"], "drop_pending_updates": True})
    ru = ("Проверю ЖК Актау перед покупкой квартиры. Пришлите скриншот или текст объявления — отвечу, есть ли разрешение, "
          "опасна ли схема оплаты и что спросить у продавца.\n\n"
          "Пәтер алар алдында Ақтау ТК-сын тексеремін. Хабарландырудың скриншотын немесе мәтінін жіберіңіз.\n\n🔒 Сообщения не сохраняются · Хабарламалар сақталмайды")
    kk = ("Пәтер сатып алар алдында Ақтау ТК-сын тексеремін. Хабарландырудың скриншотын немесе мәтінін жіберіңіз — рұқсаты бар ма, "
          "төлем схемасы қауіпті ме және сатушыдан не сұрау керек екенін айтамын.\n\n🔒 Хабарламалар сақталмайды")
    call(token, "setMyDescription", {"description": ru})
    call(token, "setMyDescription", {"description": kk, "language_code": "kk"})
    call(token, "setMyShortDescription", {"short_description": "Проверка ЖК Актау перед покупкой · Ақтау ТК-сын тексеру"})
    call(token, "setMyShortDescription", {"short_description": "Пәтер алар алдында Ақтау ТК-сын тексеру", "language_code": "kk"})
    call(token, "setMyName", {"name": "Adal Baspana · Проверка ЖК"})
    call(token, "setMyName", {"name": "Adal Baspana · ТК тексеру", "language_code": "kk"})
    call(token, "setMyCommands", {"commands": [{"command": "start", "description": "Начать · Бастау"},
                                               {"command": "help", "description": "Как пользоваться"},
                                               {"command": "privacy", "description": "Конфиденциальность"}]})
    call(token, "setMyCommands", {"commands": [{"command": "start", "description": "Бастау"},
                                               {"command": "help", "description": "Қалай пайдалану керек"},
                                               {"command": "privacy", "description": "Құпиялық"}], "language_code": "kk"})
    info = call(token, "getWebhookInfo", {})["result"]
    print(f"bot @{me['username']}: webhook {'ok' if info.get('url') else 'missing'}, pending {info.get('pending_update_count', 0)}")


if __name__ == "__main__":
    main()
