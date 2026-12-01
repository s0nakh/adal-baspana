"""Text from a screenshot of an advertisement (Alem Plus Deepseek OCR), so a post whose permit number sits on the image can be checked.

The model only transcribes. The transcription then goes through the same pipeline as typed text: every quote shown to the user is
an exact substring of the transcription, and the risk is set by the rules. Without ALEM_OCR_API_KEY the feature reports itself off.
"""
import base64
import json
import os
import re
import urllib.error
import urllib.request

URL = "https://llm.alem.ai/v1/chat/completions"
MODEL = "deepseek-ocr"
MAX_IMAGE_BYTES = 4_000_000
DATA_URL = re.compile(r"^data:image/(png|jpe?g|webp);base64,([A-Za-z0-9+/=\s]+)$")
PROMPT = "Free OCR."   # the model follows its own short instruction; a long Russian prompt returns an empty answer


class OcrError(ValueError):
    """Shown to the user as is."""


def key() -> str | None:
    value = (os.environ.get("ALEM_OCR_API_KEY") or "").strip()
    return None if not value or set(value) <= set(".") or value.startswith("<") else value


def _validate(data_url: str) -> str:
    match = DATA_URL.match((data_url or "").strip())
    if not match:
        raise OcrError("Нужна картинка PNG, JPG или WEBP")
    raw = base64.b64decode(match.group(2), validate=False)
    if not raw or len(raw) > MAX_IMAGE_BYTES:
        raise OcrError("Картинка слишком большая: до 4 МБ")
    return data_url.strip()


def _clean(text: str) -> str:
    text = re.sub(r"<\|[^|>]*\|>", "", text)                    # model control tokens, if any leak through
    text = re.sub(r"^```\w*\s*|\s*```$", "", text.strip())
    lines = [_plain(re.sub(r"[ \t]+", " ", line).strip()) for line in text.splitlines()]
    return "\n".join(line for line in lines if line)[:6000]


def _plain(line: str) -> str:
    """The model answers in Markdown; the buyer should see the words of the ad, not '##', '---' or '**'."""
    if re.fullmatch(r"[-*_=|: ]{3,}", line):                    # horizontal rules and table separators
        return ""
    line = re.sub(r"^#{1,6}\s+", "", line)                       # headings
    line = re.sub(r"^[-*+]\s+", "", line)                        # bullets
    return re.sub(r"(\*\*|__)(.+?)\1", r"\2", line).strip()        # bold


def recognise(data_url: str, transport=None) -> str:
    """The text on the image; raises OcrError with a message for the user."""
    api_key = key()
    if not api_key:
        raise OcrError("Распознавание картинок сейчас недоступно")
    payload = {"model": MODEL, "temperature": 0, "messages": [{"role": "user", "content": [
        {"type": "image_url", "image_url": {"url": _validate(data_url)}}, {"type": "text", "text": PROMPT}]}]}
    if transport is not None:
        body = transport(payload)
    else:
        request = urllib.request.Request(URL, data=json.dumps(payload).encode(), method="POST",
                                         headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=55) as response:
                body = json.loads(response.read())
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            raise OcrError("Сервис распознавания не ответил, попробуйте ещё раз") from error
    try:
        text = _clean(body["choices"][0]["message"]["content"])
    except (KeyError, IndexError, TypeError) as error:
        raise OcrError("Сервис распознавания вернул пустой ответ") from error
    if len(text) < 3:
        raise OcrError("На картинке не найден текст")
    return text
