from datetime import datetime, timezone

from adal.act import build, fingerprint, manifest
from adal.match import load_registry
from adal.qa import Passage, retrieve, verified_answer

REGISTRY = load_registry()
PASSAGES = [Passage("Ст. 12", "Договор долевого участия подлежит регистрации в акимате через единую информационную систему.", "u")]


def test_fingerprint_ignores_whitespace_but_not_words():
    assert fingerprint("a  b\n c") == fingerprint("a b c")
    assert fingerprint("a b c") != fingerprint("a b d")


def test_act_contains_hash_manifest_and_escapes_text():
    entry = {"id": "x", "title": "<b>T</b>", "text": "Бронь 500 000 тг, рассрочка без процентов, квартиры в строящемся доме. Звоните сейчас.", "url": "https://example.com/p",
             "fetched_at": "2026-11-28T10:00:00", "prediction": {"risk": "red", "flags": ["early_booking"], "evidence": [{"type": "text", "quote": "Бронь 500 000 тг"}]}}
    page = build([entry], REGISTRY, "ru", now=datetime(2026, 11, 28, tzinfo=timezone.utc))
    assert fingerprint(entry["text"]) in page and manifest([fingerprint(entry["text"])]) in page
    assert "<b>T</b>" not in page and "&lt;b&gt;T&lt;/b&gt;" in page


def test_off_topic_question_retrieves_nothing():
    assert retrieve("Какая погода в Актау сегодня?", "ru", REGISTRY) == []


def test_article_12_is_found_for_registration_question():
    assert "Ст. 12" in retrieve("Нужно ли регистрировать договор долевого участия?", "ru", REGISTRY)[0][1].title


def test_grounded_answer_passes_and_invented_answer_fails():
    ok = verified_answer("Договор долевого участия подлежит регистрации в акимате [1].", PASSAGES)
    assert ok and "[1]" not in ok[0] and ok[1] == [1]
    assert verified_answer("Штраф составляет миллион тенге и срок давности три года.", PASSAGES) is None
    assert verified_answer("Договор подлежит регистрации [7].", PASSAGES) is None


def test_unknown_complex_gets_callout_and_name_only_in_queue(tmp_path, monkeypatch):
    from adal import web
    from adal.chat import respond
    from adal.monitor import load_feed
    answer = respond("ЖК Вымышленный Парк. Бронь 500 000 тг, звоните +7 701 123 45 67, количество квартир ограничено, рассрочка без процентов!", lang="ru", specialist=False, registry=REGISTRY, feed=load_feed(), strict_lang=True)
    assert any(b["type"] == "callout" for b in answer["blocks"])
    monkeypatch.setattr(web, "QUEUE", tmp_path / "q.json")
    web.note_unknown(answer["unknown_mention"] + " +7 701 123 45 67")
    row = web.unknown_queue()[0]
    assert row["count"] == 1 and "701" not in row["name"]


def test_audit_log_is_a_hash_chain(tmp_path, monkeypatch):
    from adal import audit
    monkeypatch.setattr(audit, "PATH", tmp_path / "a.jsonl")
    monkeypatch.setattr(audit, "_ENTRIES", [])
    monkeypatch.setattr(audit, "_LOADED", True)
    audit.log("login")
    audit.log("scan", {"started": True})
    rows = audit.recent()
    assert rows["total"] == 2 and rows["intact"]
    tampered = [dict(r) for r in reversed(rows["entries"])]
    tampered[0]["detail"] = {"x": 1}
    assert not audit.verify(tampered)
