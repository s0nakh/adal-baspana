"""Voice questions for the assistant: Alem Plus Speech-to-text Kazakh (model speech-to-text-kk, OpenAI-style transcriptions API).

The browser records, converts to 16 kHz mono WAV and sends it here; the text then goes to the same assistant and its checks.
Without ALEM_STT_API_KEY the feature reports itself off.
"""
import base64
import json
import os
import urllib.error
import urllib.request
import uuid

URL = "https://llm.alem.ai/v1/audio/transcriptions"
MODEL = "speech-to-text-kk"
MAX_AUDIO_BYTES = 2_500_000          # about 75 s of 16 kHz mono 16-bit WAV


class SttError(ValueError):
    """Shown to the user as is."""


def key() -> str | None:
    value = (os.environ.get("ALEM_STT_API_KEY") or "").strip()
    return None if not value or set(value) <= set(".") or value.startswith("<") else value


def transcribe(wav_base64: str, transport=None) -> str:
    api_key = key()
    if not api_key:
        raise SttError("Голосовой ввод сейчас недоступен")
    try:
        audio = base64.b64decode(wav_base64 or "", validate=False)
    except ValueError as error:
        raise SttError("Запись повреждена") from error
    if len(audio) < 1000 or audio[:4] != b"RIFF":
        raise SttError("Запись слишком короткая")
    if len(audio) > MAX_AUDIO_BYTES:
        raise SttError("Запись слишком длинная: до минуты")
    if transport is not None:
        body = transport(audio)
    else:
        boundary = uuid.uuid4().hex
        payload = (f'--{boundary}\r\nContent-Disposition: form-data; name="model"\r\n\r\n{MODEL}\r\n'
                   f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="question.wav"\r\nContent-Type: audio/wav\r\n\r\n').encode()
        payload += audio + f"\r\n--{boundary}--\r\n".encode()
        request = urllib.request.Request(URL, data=payload, method="POST",
                                         headers={"Authorization": f"Bearer {api_key}", "Content-Type": f"multipart/form-data; boundary={boundary}"})
        try:
            with urllib.request.urlopen(request, timeout=55) as response:
                body = json.loads(response.read())
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            raise SttError("Сервис распознавания речи не ответил, попробуйте ещё раз") from error
    text = " ".join(str((body or {}).get("text", "")).split())
    if len(text) < 2 or looks_like_silence(text):
        raise SttError("Не расслышал вопрос, попробуйте ещё раз")
    return text[:600]


def looks_like_silence(text: str) -> bool:
    """On silence or noise speech models 'hear' one word over and over ("қазақстан қазақстан …"); that is not a question."""
    words = [w.strip(".,!?«»\"'").lower() for w in text.split()]
    words = [w for w in words if w]
    return len(words) >= 4 and len(set(words)) / len(words) <= 0.34
