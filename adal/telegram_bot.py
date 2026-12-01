"""Telegram bot for residents: forward an ad (text or screenshot) and get the same verdict as on the site, in Russian or Kazakh.

Webhook: Telegram POSTs updates to /api/telegram with the secret header we registered (tools/telegram_setup.py), so nobody
else can feed the bot. The bot keeps no messages: only a counter goes to the audit log. Without TELEGRAM_BOT_TOKEN it is off.
A screenshot goes through Deepseek OCR, then the same rules; the model never sets the risk.
"""
import base64
import hashlib
import hmac
import html
import json
import os
import urllib.request

from adal import ocr
from adal.chat import detect_lang, respond
from adal.match import Complex

API = "https://api.telegram.org"
MAX_PHOTO_BYTES = 4_000_000
LONG_TEXT = 140                # longer than this: treated as a pasted advertisement and checked
TIMEOUT_S = 20
SITE = "https://adal-baspana-zerolatency.netlify.app"
RISK_ICON = {"red": "🔴", "yellow": "🟡", "green": "🟢", "insufficient_data": "⚪", "not_applicable": "🏠"}
START = ("<b>Adal Baspana</b> · Ақтау\n\n"
         "🇷🇺 Проверю ЖК перед покупкой квартиры: есть ли разрешение, опасна ли схема оплаты, что спросить у продавца.\n\n"
         "🇰🇿 Пәтер сатып алар алдында ТК-ны тексеремін: рұқсаты бар ма, төлем схемасы қауіпті ме, сатушыдан не сұрау керек.\n\n"
         "Выберите язык · Тілді таңдаңыз 👇")
LANG_BUTTONS = {"inline_keyboard": [[{"text": "🇷🇺 Русский", "callback_data": "lang:ru"}, {"text": "🇰🇿 Қазақша", "callback_data": "lang:kk"}]]}
HOWTO = {
    "ru": ("<b>Как пользоваться</b>\n\n"
           "📷 Пришлите <b>скриншот</b> объявления из Instagram, WhatsApp или Krisha\n"
           "✍️ или перешлите <b>текст</b> объявления\n"
           "❓ или спросите: <i>«можно купить в ЖК Centrium?»</i>\n\n"
           "В ответ: 🔴🟡🟢 уровень риска, цитаты из объявления, что спросить у продавца и ссылка на официальный источник.\n\n"
           "Пишите на русском или казахском — отвечу на том же языке.\n"
           "🔒 Я не храню ваши сообщения и фото: /privacy\n\n"
           f"Сайт: {SITE}"),
    "kk": ("<b>Қалай пайдалану керек</b>\n\n"
           "📷 Instagram, WhatsApp немесе Krisha-дағы хабарландырудың <b>скриншотын</b> жіберіңіз\n"
           "✍️ немесе хабарландыру <b>мәтінін</b> жіберіңіз\n"
           "❓ немесе сұраңыз: <i>«Centrium ТК-дан пәтер алуға бола ма?»</i>\n\n"
           "Жауабында: 🔴🟡🟢 тәуекел деңгейі, хабарландырудан дәйексөздер, сатушыдан не сұрау керек және ресми дереккөзге сілтеме.\n\n"
           "Орысша немесе қазақша жазыңыз — сол тілде жауап беремін.\n"
           "🔒 Хабарламалар мен суреттеріңізді сақтамаймын: /privacy\n\n"
           f"Сайт: {SITE}"),
}
PRIVACY = {
    "ru": ("🔒 <b>Конфиденциальность</b>\n\n"
           "• Я не храню ваши сообщения, фото, имя и номер телефона: ответ готовится и сразу забывается.\n"
           "• Скриншот на время распознавания передаётся сервису Alem Plus (Казахстан) и не сохраняется.\n"
           "• В журнал пишется только счётчик проверок, без текста.\n"
           "• Не присылайте свои документы, ИИН и данные карт: для проверки ЖК они не нужны.\n\n"
           "Сервис даёт справку, а не юридическое заключение."),
    "kk": ("🔒 <b>Құпиялық</b>\n\n"
           "• Хабарламаларыңызды, суреттеріңізді, атыңыз бен телефон нөміріңізді сақтамаймын: жауап дайындалады да, бірден ұмытылады.\n"
           "• Скриншот тану кезінде ғана Alem Plus сервисіне (Қазақстан) беріледі және сақталмайды.\n"
           "• Журналға мәтінсіз тек тексерулер саны жазылады.\n"
           "• Өз құжаттарыңызды, ЖСН-ді және карта деректерін жібермеңіз: ТК-ны тексеруге олар қажет емес.\n\n"
           "Сервис заңгерлік қорытынды емес, анықтама береді."),
}
NOTE = {"ru": "Это справка, а не юридическое заключение. Перед оплатой проверьте объект на портале КЖК.",
        "kk": "Бұл заңгерлік қорытынды емес, анықтама. Төлем жасамас бұрын нысанды ҚТК порталында тексеріңіз."}
PHOTO_ERROR = {"ru": "Не получилось прочитать текст на картинке. Пришлите текст объявления сообщением.",
               "kk": "Суреттегі мәтінді оқу мүмкін болмады. Хабарландыру мәтінін хабарлама етіп жіберіңіз."}


def token() -> str | None:
    value = (os.environ.get("TELEGRAM_BOT_TOKEN") or "").strip()
    return None if not value or set(value) <= set(".") or value.startswith("<") else value


def webhook_secret(bot_token: str) -> str:
    """Stable secret for the webhook header, derived from the bot token (no extra variable to keep)."""
    return hmac.new(bot_token.encode(), b"adal-baspana-webhook", hashlib.sha256).hexdigest()[:48]


def _call(method: str, payload: dict, bot_token: str, raw: bool = False):
    request = urllib.request.Request(f"{API}/bot{bot_token}/{method}", data=json.dumps(payload).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
        body = response.read()
    return body if raw else json.loads(body)


def _photo_data_url(file_id: str, bot_token: str) -> str:
    info = _call("getFile", {"file_id": file_id}, bot_token)["result"]
    if int(info.get("file_size") or 0) > MAX_PHOTO_BYTES:
        raise ocr.OcrError("photo too large")
    with urllib.request.urlopen(f"{API}/file/bot{bot_token}/{info['file_path']}", timeout=TIMEOUT_S) as response:
        data = response.read(MAX_PHOTO_BYTES + 1)
    kind = "png" if data[:4] == b"\x89PNG" else "jpeg"
    return f"data:image/{kind};base64," + base64.b64encode(data).decode()


def render(blocks: list[dict]) -> str:
    """Chat blocks of the site as Telegram HTML (only the tags Telegram allows)."""
    esc = html.escape
    out: list[str] = []
    for b in blocks:
        kind = b.get("type")
        if kind == "verdict":
            out.append(f"{RISK_ICON.get(b.get('risk'), '⚪')} <b>{esc(b.get('sub', ''))}</b> · {esc(b.get('title', ''))}")
            if b.get("explain") or b.get("text"):
                out.append(esc(b.get("explain") or b.get("text")))
            if b.get("flags"):
                out.append("⚠️ " + esc(", ".join(b["flags"])))
            if b.get("quotes"):
                out.append("💬 " + "; ".join(f"«{esc(q)}»" for q in b["quotes"][:3]))
            if b.get("questions"):
                out.append("<b>Что спросить у продавца:</b>\n" + "\n".join(f"• {esc(q)}" for q in b["questions"][:4]))
            if b.get("link") and b["link"].get("url"):
                out.append(f"<a href=\"{esc(b['link']['url'])}\">{esc(b['link'].get('label') or 'Источник')}</a>")
        elif kind in ("text", "callout"):
            text = esc(b.get("text") or b.get("title") or "")
            out.append(text.replace("**", ""))
        elif kind == "heading":
            out.append(f"<b>{esc(b.get('text', ''))}</b>")
        elif kind in ("list", "checklist"):
            if b.get("title"):
                out.append(f"<b>{esc(b['title'])}</b>")
            out.append("\n".join(f"• {esc(i)}" for i in b.get("items", [])[:6]))
        elif kind == "sources" and b.get("items"):
            out.append("\n".join(f"<a href=\"{esc(s['url'])}\">{esc(s['label'])}</a>" for s in b["items"][:3]))
    text = "\n\n".join(part for part in out if part.strip())
    return text[:3900] or "—"


def answer(update: dict, registry: list[Complex], feed: dict, bot_token: str, qa_llm=None) -> tuple[int | None, str, str]:
    """(chat_id, reply HTML, what happened) for one Telegram update."""
    message = update.get("message") or update.get("edited_message") or {}
    chat_id = (message.get("chat") or {}).get("id")
    if not chat_id:
        return None, "", "ignored"
    text = (message.get("text") or message.get("caption") or "").strip()
    lang = detect_lang(text, "kk" if (message.get("from") or {}).get("language_code") == "kk" else "ru") if text else \
        ("kk" if (message.get("from") or {}).get("language_code") == "kk" else "ru")
    if text.startswith("/start"):
        return chat_id, START, "start"
    if text.startswith("/help") or text.startswith("/lang"):
        return chat_id, HOWTO[lang], "help"
    if text.startswith("/privacy"):
        return chat_id, PRIVACY[lang], "privacy"
    from_photo = False
    if message.get("photo"):
        try:
            ocr_text = ocr.recognise(_photo_data_url(message["photo"][-1]["file_id"], bot_token))
            text = (text + "\n" + ocr_text).strip()
            from_photo = True
        except (ocr.OcrError, OSError, KeyError, ValueError):
            return chat_id, PHOTO_ERROR[lang], "photo_failed"
    if not text:
        return chat_id, HOWTO[lang], "empty"
    check = from_photo or len(text) > LONG_TEXT or text.count("\n") >= 2
    result = respond(text[:4000], lang=lang, specialist=False, registry=registry, feed=feed, qa_llm=qa_llm,
                     strict_lang=False, force_check=check)
    reply = render(result.get("blocks", []))
    if from_photo:
        reply = ("📷 <i>Текст распознан с картинки (Deepseek OCR).</i>" if lang == "ru" else "📷 <i>Мәтін суреттен танылды (Deepseek OCR).</i>") + "\n\n" + reply
    return chat_id, reply + "\n\n<i>" + NOTE[lang] + "</i>", \
        "photo" if from_photo else ("check" if check else "question")


def send(chat_id: int, text: str, bot_token: str, keyboard: dict | None = None) -> None:
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    if keyboard:
        payload["reply_markup"] = keyboard
    _call("sendMessage", payload, bot_token)


def handle(update: dict, registry: list[Complex], feed: dict, bot_token: str, qa_llm=None) -> str:
    """Answer one update (a message or a language button) and return what happened, for the audit counter."""
    callback = update.get("callback_query")
    if callback:
        lang = "kk" if callback.get("data") == "lang:kk" else "ru"
        _call("answerCallbackQuery", {"callback_query_id": callback["id"]}, bot_token)
        chat_id = ((callback.get("message") or {}).get("chat") or {}).get("id")
        if chat_id:
            send(chat_id, HOWTO[lang], bot_token)
        return "lang"
    chat_id, reply, kind = answer(update, registry, feed, bot_token, qa_llm)
    if chat_id:
        send(chat_id, reply, bot_token, LANG_BUTTONS if kind == "start" else None)
    return kind
