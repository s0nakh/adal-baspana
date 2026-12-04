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
import time
import urllib.request
from dataclasses import dataclass

from adal import ocr, renders, state
from adal.chat import detect_lang, respond
from adal.match import Complex
from adal.privacy import mask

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


def _photo_bytes(file_id: str, bot_token: str) -> bytes:
    info = _call("getFile", {"file_id": file_id}, bot_token)["result"]
    if int(info.get("file_size") or 0) > MAX_PHOTO_BYTES:
        raise ocr.OcrError("photo too large")
    with urllib.request.urlopen(f"{API}/file/bot{bot_token}/{info['file_path']}", timeout=TIMEOUT_S) as response:
        return response.read(MAX_PHOTO_BYTES + 1)


def _data_url(data: bytes) -> str:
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


@dataclass
class Reply:
    chat_id: int | None
    text: str
    kind: str
    keyboard: dict | None = None


UNSUPPORTED = {"ru": "Голосовые, видео и стикеры я пока не читаю. Пришлите <b>текст</b> или <b>скриншот</b> объявления.",
               "kk": "Дауыстық хабарламаларды, бейне мен стикерлерді әзірге оқымаймын. Хабарландырудың <b>мәтінін</b> немесе <b>скриншотын</b> жіберіңіз."}
REPORT_BUTTON = {"ru": "🚩 Сообщить в Управление (анонимно)", "kk": "🚩 Басқармаға хабарлау (жасырын)"}
REPORT_DONE = {"ru": "Спасибо! Сигнал анонимно передан специалисту Управления строительства. Ваше имя и номер не передаются.",
               "kk": "Рақмет! Белгі құрылыс басқармасының маманына жасырын жіберілді. Атыңыз бен нөміріңіз берілмейді."}
REPORT_ALREADY = {"ru": "Это объявление уже передано специалисту Управления — повторно отправлять не нужно. Спасибо!",
                  "kk": "Бұл хабарландыру басқарма маманына жіберілген — қайта жіберудің қажеті жоқ. Рақмет!"}
REPORT_GONE = {"ru": "Этот сигнал уже отправлен или устарел. Перешлите объявление ещё раз.",
               "kk": "Бұл белгі жіберілген немесе ескірген. Хабарландыруды қайта жіберіңіз."}
SPECIALIST_ON = ("✅ Этот чат подписан на уведомления Adal Baspana: новые сигналы жителей.\n/stop — отписаться.")
SPECIALIST_OFF = "Уведомления отключены."
SPECIALIST_BAD = "Неверный код специалиста."
DRAFT_TTL_S = 24 * 3600
DRAFTS_PATH = state.path("signal_drafts.json")
CHATS_PATH = state.path("specialist_chats.json")


def _load(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default
    except (OSError, ValueError):
        return default


def _save(path, data) -> None:
    try:
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def _draft(text: str) -> str:
    """Keep the depersonalised ad for a day, so the 🚩 button can send it; only a short id goes into the button."""
    now = time.time()
    drafts = {k: v for k, v in _load(DRAFTS_PATH, {}).items() if now - v.get("t", 0) < DRAFT_TTL_S}
    key = hashlib.sha256(text.encode()).hexdigest()[:16]
    drafts[key] = {"text": mask(text)[:4000], "t": now}
    _save(DRAFTS_PATH, drafts)
    return key


def take_draft(key: str) -> str | None:
    drafts = _load(DRAFTS_PATH, {})
    item = drafts.pop(key, None)
    _save(DRAFTS_PATH, drafts)
    return item["text"] if item and time.time() - item.get("t", 0) < DRAFT_TTL_S else None


def specialist_chats() -> list[int]:
    return [int(c) for c in _load(CHATS_PATH, [])]


def reply_for(update: dict, registry: list[Complex], feed: dict, bot_token: str, qa_llm=None, pin_ok=None) -> Reply:
    message = update.get("message") or update.get("edited_message") or {}
    chat_id = (message.get("chat") or {}).get("id")
    if not chat_id:
        return Reply(None, "", "ignored")
    text = (message.get("text") or message.get("caption") or "").strip()
    sender_lang = "kk" if (message.get("from") or {}).get("language_code") == "kk" else "ru"
    lang = detect_lang(text, sender_lang) if text else sender_lang
    command = text.split()[0].split("@")[0].lower() if text.startswith("/") else ""
    if command == "/start":
        return Reply(chat_id, START, "start", LANG_BUTTONS)
    if command in ("/help", "/lang"):
        return Reply(chat_id, HOWTO[lang], "help")
    if command == "/privacy":
        return Reply(chat_id, PRIVACY[lang], "privacy")
    if command == "/specialist":
        code = text.split(maxsplit=1)[1].strip() if len(text.split(maxsplit=1)) > 1 else ""
        if pin_ok is None or not pin_ok(code):
            return Reply(chat_id, SPECIALIST_BAD, "specialist_bad")
        _save(CHATS_PATH, sorted(set(specialist_chats()) | {int(chat_id)}))
        return Reply(chat_id, SPECIALIST_ON, "specialist_on")
    if command == "/stop":
        _save(CHATS_PATH, [c for c in specialist_chats() if c != int(chat_id)])
        return Reply(chat_id, SPECIALIST_OFF, "specialist_off")
    if command:
        return Reply(chat_id, HOWTO[lang], "help")
    image = message["photo"][-1]["file_id"] if message.get("photo") else None
    document = message.get("document") or {}
    if not image and str(document.get("mime_type", "")).startswith("image/"):
        image = document.get("file_id")             # a screenshot sent "as a file"
    if not image and not text and any(message.get(k) for k in ("voice", "audio", "video", "video_note", "sticker", "animation", "document")):
        return Reply(chat_id, UNSUPPORTED[lang], "unsupported")
    from_photo, photo = False, b""
    if image:
        try:
            photo = _photo_bytes(image, bot_token)
            ocr_text = ocr.recognise(_data_url(photo))
            text = (text + "\n" + ocr_text).strip()
            from_photo = True
        except (ocr.OcrError, OSError, KeyError, ValueError):
            return Reply(chat_id, PHOTO_ERROR[lang], "photo_failed")
    if not text:
        return Reply(chat_id, HOWTO[lang], "empty")
    check = from_photo or len(text) > LONG_TEXT or text.count("\n") >= 2
    result = respond(text[:4000], lang=lang, specialist=False, registry=registry, feed=feed, qa_llm=qa_llm,
                     strict_lang=False, force_check=check)
    blocks = result.get("blocks", [])
    reply = render(blocks)
    if from_photo:
        reply = ("📷 <i>Текст распознан с картинки (Deepseek OCR).</i>" if lang == "ru" else "📷 <i>Мәтін суреттен танылды (Deepseek OCR).</i>") + "\n\n" + reply
    if photo:                                       # whose picture is it? (catalogue fingerprints, adal/renders.py)
        ad_complex = next((b.get("complex_id") for b in blocks if b.get("type") == "verdict"), None)
        found = renders.notice(renders.match_jpeg(photo, renders.load_library()), ad_complex, lang)
        if found:
            reply += f"\n\n{html.escape(found['text'])}\n<a href=\"{html.escape(found['link']['url'])}\">{html.escape(found['link']['label'])}</a>"
    risky = check and any(b.get("type") == "verdict" and b.get("risk") in ("red", "yellow") for b in blocks)
    keyboard = {"inline_keyboard": [[{"text": REPORT_BUTTON[lang], "callback_data": "report:" + _draft(text)}]]} if risky else None
    return Reply(chat_id, reply + "\n\n<i>" + NOTE[lang] + "</i>", "photo" if from_photo else ("check" if check else "question"), keyboard)


def answer(update: dict, registry: list[Complex], feed: dict, bot_token: str, qa_llm=None) -> tuple[int | None, str, str]:
    """(chat_id, reply HTML, what happened) for one Telegram update."""
    r = reply_for(update, registry, feed, bot_token, qa_llm)
    return r.chat_id, r.text, r.kind


def send(chat_id: int, text: str, bot_token: str, keyboard: dict | None = None) -> None:
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    if keyboard:
        payload["reply_markup"] = keyboard
    _call("sendMessage", payload, bot_token)


def notify_specialists(text: str, bot_token: str) -> int:
    """Send a short notice to every chat subscribed with /specialist; returns how many were reached."""
    sent = 0
    for chat in specialist_chats():
        try:
            send(chat, text, bot_token)
            sent += 1
        except OSError:
            continue
    return sent


def handle(update: dict, registry: list[Complex], feed: dict, bot_token: str, qa_llm=None, pin_ok=None, on_signal=None) -> str:
    """Answer one update (a message, a language button or the 🚩 button) and return what happened, for the audit counter."""
    callback = update.get("callback_query")
    if callback:
        data = str(callback.get("data") or "")
        chat_id = ((callback.get("message") or {}).get("chat") or {}).get("id")
        lang = "kk" if (callback.get("from") or {}).get("language_code") == "kk" or data == "lang:kk" else "ru"
        _call("answerCallbackQuery", {"callback_query_id": callback.get("id", "")}, bot_token)
        if data.startswith("report:"):
            text = take_draft(data.split(":", 1)[1])
            result = on_signal(text, "telegram") if text and on_signal is not None else False
            if chat_id:
                send(chat_id, REPORT_ALREADY[lang] if result == "duplicate" else REPORT_DONE[lang] if result else REPORT_GONE[lang], bot_token)
            return "signal_duplicate" if result == "duplicate" else "signal" if result else "signal_gone"
        if chat_id and data.startswith("lang:"):
            send(chat_id, HOWTO[lang], bot_token)
        return "lang"
    r = reply_for(update, registry, feed, bot_token, qa_llm, pin_ok)
    if r.chat_id:
        send(r.chat_id, r.text, bot_token, r.keyboard)
    return r.kind
