"""Telegram bot: the same verdict as the site, a screenshot error is explained, nothing runs without the secret."""
from adal import telegram_bot
from adal.match import load_registry

REGISTRY = load_registry()
AD = "ЖК Centrium! 2-комнатные квартиры, рассрочка без % и переплат от застройщика, первоначальный взнос от 30%. Звоните, количество квартир ограничено."


def update(text=None, photo=False, lang="ru"):
    message = {"chat": {"id": 7}, "from": {"language_code": lang}}
    if text is not None:
        message["text"] = text
    if photo:
        message["photo"] = [{"file_id": "x"}]
    return {"message": message}


def test_a_forwarded_advertisement_gets_the_red_verdict_with_quotes():
    chat_id, reply, kind = telegram_bot.answer(update(AD), REGISTRY, {}, "token")
    assert chat_id == 7 and kind == "check" and "🔴" in reply and "Centrium" in reply and "«" in reply


def test_start_explains_how_to_use_the_bot():
    _, reply, kind = telegram_bot.answer(update("/start"), REGISTRY, {}, "token")
    assert kind == "start" and "Ақтау" in reply and "Выберите язык" in reply


def test_an_unreadable_screenshot_is_explained(monkeypatch):
    monkeypatch.setattr(telegram_bot, "_photo_bytes", lambda file_id, token: (_ for _ in ()).throw(OSError("down")))
    _, reply, kind = telegram_bot.answer(update(photo=True), REGISTRY, {}, "token")
    assert kind == "photo_failed" and "текст" in reply


def test_html_from_an_advertisement_is_escaped():
    assert "<script>" not in telegram_bot.render([{"type": "text", "text": "<script>x</script>"}])


def test_the_webhook_secret_is_stable_and_depends_on_the_token():
    assert telegram_bot.webhook_secret("a") == telegram_bot.webhook_secret("a") != telegram_bot.webhook_secret("b")


def test_a_question_in_kazakh_is_answered_in_kazakh():
    _, reply, _ = telegram_bot.answer(update("Centrium ТК-дан пәтер алуға бола ма?"), REGISTRY, {}, "token")
    assert "Бұл заңгерлік қорытынды емес" in reply


def test_privacy_command_says_nothing_is_stored():
    _, reply, kind = telegram_bot.answer(update("/privacy"), REGISTRY, {}, "token")
    assert kind == "privacy" and "не храню" in reply



import pytest  # noqa: E402


@pytest.fixture()
def bot(tmp_path, monkeypatch):
    monkeypatch.setattr(telegram_bot, "DRAFTS_PATH", tmp_path / "drafts.json")
    monkeypatch.setattr(telegram_bot, "CHATS_PATH", tmp_path / "chats.json")
    sent = []
    monkeypatch.setattr(telegram_bot, "_call", lambda method, payload, token, raw=False: sent.append((method, payload)) or {"ok": True})
    return sent


def test_a_risky_verdict_offers_the_report_button_and_the_report_is_anonymous(bot):
    reports = []
    telegram_bot.handle(update(AD + " Звоните +7 701 123 45 67"), REGISTRY, {}, "t", on_signal=lambda text, channel: reports.append(text) or True)
    keyboard = bot[-1][1]["reply_markup"]["inline_keyboard"][0][0]
    assert keyboard["callback_data"].startswith("report:") and len(keyboard["callback_data"]) <= 64
    kind = telegram_bot.handle({"callback_query": {"id": "1", "data": keyboard["callback_data"], "message": {"chat": {"id": 7}}}},
                               REGISTRY, {}, "t", on_signal=lambda text, channel: reports.append(text) or True)
    assert kind == "signal" and "701" not in reports[0] and "<phone>" in reports[0]
    again = telegram_bot.handle({"callback_query": {"id": "2", "data": keyboard["callback_data"], "message": {"chat": {"id": 7}}}},
                                REGISTRY, {}, "t", on_signal=lambda text, channel: True)
    assert again == "signal_gone"                       # pressing twice does not send twice


def test_a_safe_question_has_no_report_button(bot):
    telegram_bot.handle(update("/start"), REGISTRY, {}, "t")
    telegram_bot.handle(update("как проверить застройщика?"), REGISTRY, {}, "t")
    assert all("report:" not in str(payload.get("reply_markup")) for _, payload in bot)


def test_specialist_subscribes_only_with_the_right_code(bot):
    ok = lambda code: code == "4321"  # noqa: E731
    assert telegram_bot.reply_for(update("/specialist 0000"), REGISTRY, {}, "t", pin_ok=ok).kind == "specialist_bad"
    assert telegram_bot.reply_for(update("/specialist"), REGISTRY, {}, "t", pin_ok=ok).kind == "specialist_bad"
    assert telegram_bot.reply_for(update("/specialist 4321"), REGISTRY, {}, "t", pin_ok=ok).kind == "specialist_on"
    assert telegram_bot.specialist_chats() == [7]
    assert telegram_bot.notify_specialists("test", "t") == 1
    telegram_bot.reply_for(update("/stop"), REGISTRY, {}, "t")
    assert telegram_bot.specialist_chats() == []


@pytest.mark.parametrize("extra", [{"voice": {"file_id": "v"}}, {"sticker": {"file_id": "s"}}, {"video": {"file_id": "x"}},
                                   {"document": {"file_id": "d", "mime_type": "application/pdf"}}])
def test_voice_stickers_and_other_files_get_a_hint(bot, extra):
    message = {"chat": {"id": 7}, "from": {}, **extra}
    assert telegram_bot.reply_for({"message": message}, REGISTRY, {}, "t").kind == "unsupported"


def test_a_screenshot_sent_as_a_file_is_read(bot, monkeypatch):
    monkeypatch.setattr(telegram_bot, "_photo_bytes", lambda file_id, token: b"\x89PNGAAAA")
    monkeypatch.setattr(telegram_bot.ocr, "recognise", lambda data_url: AD)
    message = {"chat": {"id": 7}, "from": {}, "document": {"file_id": "d", "mime_type": "image/jpeg"}}
    assert telegram_bot.reply_for({"message": message}, REGISTRY, {}, "t").kind == "photo"


@pytest.mark.parametrize("text, kind", [("/start@abaspanabot", "start"), ("/START", "start"), ("/foo", "help"), ("", "empty")])
def test_commands_as_people_type_them(bot, text, kind):
    assert telegram_bot.reply_for(update(text), REGISTRY, {}, "t").kind == kind


def test_updates_without_a_chat_are_ignored(bot):
    assert telegram_bot.handle({"update_id": 1}, REGISTRY, {}, "t") == "ignored"
    assert telegram_bot.handle({"callback_query": {"id": "1", "data": "nonsense"}}, REGISTRY, {}, "t") == "lang"



def test_a_report_of_an_already_reported_ad_says_so(bot):
    telegram_bot.handle(update(AD), REGISTRY, {}, "t")
    data = bot[-1][1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"]
    kind = telegram_bot.handle({"callback_query": {"id": "1", "data": data, "message": {"chat": {"id": 7}}}}, REGISTRY, {}, "t",
                               on_signal=lambda text, channel: "duplicate")
    assert kind == "signal_duplicate" and "уже передано" in bot[-1][1]["text"]


def test_a_photo_of_another_complex_is_named_with_the_catalogue_link(bot, monkeypatch):
    from pathlib import Path
    from adal import renders
    from adal.jpeg_dc import grey_eighth
    jpeg = (Path(__file__).parent / "fixtures" / "synthetic_baseline.jpg").read_bytes()
    w, h, px = grey_eighth(jpeg)
    library = [{"complex": "Чужой ЖК", "complex_id": "AKT-ELSE", "page": "https://example.org/else", "image": "https://example.org/1.jpg",
                "source": "example.org", "ratio": w / h, "fingerprints": renders.crops(renders.Grey(w, h, px))}]
    monkeypatch.setattr(telegram_bot.renders, "load_library", lambda: library)
    monkeypatch.setattr(telegram_bot, "_photo_bytes", lambda file_id, token: jpeg)
    monkeypatch.setattr(telegram_bot.ocr, "recognise", lambda data_url: AD)
    message = {"chat": {"id": 7}, "from": {}, "photo": [{"file_id": "p"}]}
    reply = telegram_bot.reply_for({"message": message}, REGISTRY, {}, "t")
    assert reply.kind == "photo" and "«Чужой ЖК»" in reply.text and "https://example.org/else" in reply.text
