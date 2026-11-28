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
