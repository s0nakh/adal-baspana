"""A resident's report always reaches the subscribed specialist, also when the same ad is reported again."""
from adal import web


def test_a_repeated_report_is_counted_and_still_notifies(monkeypatch):
    sent = []
    monkeypatch.setattr(web, "UPLOADS", [])
    monkeypatch.setattr(web, "save_uploads", lambda: None)
    monkeypatch.setattr(web, "_signal_times", [])
    monkeypatch.setattr(web.audit, "log", lambda *a, **k: None)
    monkeypatch.setattr(web.telegram_bot, "token", lambda: "t")
    monkeypatch.setattr(web.telegram_bot, "notify_specialists", lambda text, token: sent.append(text) or 1)
    ad = "ЖК Centrium! Рассрочка 0% от застройщика, бронь 100 000 тг"
    assert web.add_signal(ad, "site") and web.add_signal(ad, "telegram")
    assert len(web.UPLOADS) == 1 and web.UPLOADS[0]["reports"] == 2
    assert len(sent) == 2 and "Повторный сигнал" in sent[1] and "Centrium" in sent[1]
