"""Specialist sessions: a fresh token per login, refused after logout and after idle time."""
from adal import web


def test_logout_ends_only_that_session():
    first, second = web.new_session(), web.new_session()
    assert first != second and web.session_ok(first)
    web.end_session(first)
    assert not web.session_ok(first) and web.session_ok(second)


def test_idle_session_expires(monkeypatch):
    token = web.new_session()
    now = web.time.time()
    monkeypatch.setattr(web.time, "time", lambda: now + web.SESSION_IDLE_S + 1)
    assert not web.session_ok(token)


def test_empty_token_is_refused():
    assert not web.session_ok("")
