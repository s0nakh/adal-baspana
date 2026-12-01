"""Screenshot OCR: input checks and the cleaned transcription (no network: a fake transport)."""
import base64

import pytest

from adal import ocr

PNG = "data:image/png;base64," + base64.b64encode(b"\x89PNG fake image bytes").decode()


def test_without_a_key_the_feature_is_off(monkeypatch):
    monkeypatch.delenv("ALEM_OCR_API_KEY", raising=False)
    with pytest.raises(ocr.OcrError):
        ocr.recognise(PNG)


def test_not_an_image_is_refused(monkeypatch):
    monkeypatch.setenv("ALEM_OCR_API_KEY", "test-key")
    with pytest.raises(ocr.OcrError):
        ocr.recognise("data:text/html;base64,PGh0bWw+")


def test_transcription_is_cleaned(monkeypatch):
    monkeypatch.setenv("ALEM_OCR_API_KEY", "test-key")
    answer = {"choices": [{"message": {"content": "```\nЖК Terra Nova   \n\nБронь 500 000 тг<|end|>\n```"}}]}
    assert ocr.recognise(PNG, transport=lambda payload: answer) == "ЖК Terra Nova\nБронь 500 000 тг"


def test_voice_input_checks(monkeypatch):
    from adal import stt
    monkeypatch.setenv("ALEM_STT_API_KEY", "test-key")
    with pytest.raises(stt.SttError):
        stt.transcribe(base64.b64encode(b"not a wav").decode())
    wav = base64.b64encode(b"RIFF" + b"\0" * 2000).decode()
    assert stt.transcribe(wav, transport=lambda audio: {"text": "  құрылысшы   бронь сұрап тұр "}) == "құрылысшы бронь сұрап тұр"


def test_markdown_marks_of_the_model_are_removed():
    from adal.ocr import _clean
    raw = "# ALAN DEVELOPMENT\n## Рассрочка\nбез % и переплат\n---\n**Первоначальный взнос от 30%**\n- Лоджия"
    assert _clean(raw) == "ALAN DEVELOPMENT\nРассрочка\nбез % и переплат\nПервоначальный взнос от 30%\nЛоджия"


def test_a_word_repeated_on_silence_is_not_taken_as_a_question():
    from adal.stt import looks_like_silence
    assert looks_like_silence("қазақстан қазақстан қазақстан қазақстан қазақстан")
    assert not looks_like_silence("Centrium ТК-дан пәтер алуға бола ма")
