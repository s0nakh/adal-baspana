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
    monkeypatch.setattr(telegram_bot, "_photo_data_url", lambda file_id, token: (_ for _ in ()).throw(OSError("down")))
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
