"""The same ad reported twice is taken once: no copy in the feed and no second notice; nothing about the sender is stored."""
from adal import web
from adal.dedupe import fold_signals, same_ad


def test_a_repeated_report_is_refused_without_a_second_notice(monkeypatch):
    sent = []
    monkeypatch.setattr(web, "UPLOADS", [])
    monkeypatch.setattr(web, "save_uploads", lambda: None)
    monkeypatch.setattr(web, "_signal_times", [])
    monkeypatch.setattr(web.audit, "log", lambda *a, **k: None)
    monkeypatch.setattr(web.telegram_bot, "token", lambda: "t")
    monkeypatch.setattr(web.telegram_bot, "notify_specialists", lambda text, token: sent.append(text) or 1)
    ad = "ЖК Centrium! Рассрочка 0% от застройщика, бронь 100 000 тг"
    assert web.add_signal(ad, "site") is True
    assert web.add_signal(ad + "  ", "telegram") == "duplicate"
    assert len(web.UPLOADS) == 1 and len(sent) == 1 and "Centrium" in sent[0]


def test_the_same_ad_a_day_later_is_news_again(monkeypatch):
    sent = []
    monkeypatch.setattr(web, "UPLOADS", [])
    monkeypatch.setattr(web, "save_uploads", lambda: None)
    monkeypatch.setattr(web, "_signal_times", [])
    monkeypatch.setattr(web.audit, "log", lambda *a, **k: None)
    monkeypatch.setattr(web.telegram_bot, "token", lambda: "t")
    monkeypatch.setattr(web.telegram_bot, "notify_specialists", lambda text, token: sent.append(text) or 1)
    ad = "ЖК Centrium! Рассрочка 0% от застройщика, бронь 100 000 тг"
    assert web.add_signal(ad, "site") is True
    web.UPLOADS[0]["fetched_at"] = "2026-11-01T00:00:00+00:00"          # reported a month ago
    assert web.add_signal(ad, "site") is True and len(web.UPLOADS) == 1 and len(sent) == 2


TYPED = "ЖК Centrium — квартиры в центре Актау.\nРассрочка 0% от застройщика, первоначальный взнос от 30%.\nБронь квартиры — 100 000 ₸. Количество квартир ограничено!"
SCREENSHOT = ("XK Centrium\nКвартиры в центре Актау\nРассрочка 0% от застройщика\nПервоначальный взнос от 30%\nБронь квартиры — 100 000 ₸\n"
              "Количество квартир ограничено!\nУспейте забронировать до конца месяца.")
OTHER = "ЖК Мунара, 29А мкрн. Квартиры от 150 000 тг за м2, ипотека 7-20-25, сдача в 2027 году, звоните менеджеру"


def quiet(monkeypatch, feed=()):
    sent = []
    monkeypatch.setattr(web, "UPLOADS", [])
    monkeypatch.setattr(web, "save_uploads", lambda: None)
    monkeypatch.setattr(web, "_signal_times", [])
    monkeypatch.setattr(web, "load_feed", lambda: {"items": list(feed)})
    monkeypatch.setattr(web.audit, "log", lambda *a, **k: None)
    monkeypatch.setattr(web.telegram_bot, "token", lambda: "t")
    monkeypatch.setattr(web.telegram_bot, "notify_specialists", lambda text, token: sent.append(text) or 1)
    return sent


def test_a_screenshot_of_an_ad_already_typed_in_is_the_same_report(monkeypatch):
    sent = quiet(monkeypatch)
    assert web.add_signal(TYPED, "site") is True
    assert web.add_signal(SCREENSHOT, "telegram") == "duplicate"
    assert len(web.UPLOADS) == 1 and web.UPLOADS[0]["reports"] == 2 and len(sent) == 1
    assert web.add_signal(OTHER, "site") is True and len(web.UPLOADS) == 2


def test_a_report_of_an_ad_the_scanner_found_lands_on_that_feed_row(monkeypatch):
    feed_item = {"id": "s:AKT-R-017", "text": SCREENSHOT + "\nПишите в Direct", "priority": "medium", "title": "Centrium"}
    sent = quiet(monkeypatch, [feed_item])
    assert web.add_signal(TYPED, "site") is True
    assert web.UPLOADS[0]["same_as"] == "s:AKT-R-017"
    assert "item=s%3AAKT-R-017" in sent[0] and "уже есть в ленте" in sent[0]
    rows = fold_signals(web.UPLOADS, [feed_item])
    assert [r["id"] for r in rows] == ["s:AKT-R-017"] and rows[0]["resident_reports"] == 1 and rows[0]["priority"] == "high"


def test_stored_repeats_are_shown_as_one_row_and_short_texts_need_an_exact_match():
    stored = [{"id": "u:1", "kind": "signal", "text": TYPED, "reports": 1}, {"id": "u:2", "kind": "signal", "text": SCREENSHOT},
              {"id": "u:3", "kind": "upload", "text": TYPED}]
    rows = fold_signals(stored, [])
    assert [r["id"] for r in rows] == ["u:1", "u:3"] and rows[0]["reports"] == 2
    assert not same_ad("бронь 100 000", "бронь 200 000") and same_ad("Бронь  100 000", "бронь 100 000")
