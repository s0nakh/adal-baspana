"""The same ad reported twice is taken once: no copy in the feed and no second notice; nothing about the sender is stored."""
from adal import web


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
