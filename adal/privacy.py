"""Personal data minimisation (Law of the Republic of Kazakhstan No. 94-V "On personal data and their protection").

The service does not need anyone's personal data to check a housing complex, so it does not keep any: phone numbers, e-mail
addresses, individual identification numbers (IIN) and card numbers are replaced by placeholders before a text is stored
(specialist uploads, radar feed) and before it is sent to a language model. Company BINs stay: the developer's BIN is what the
buyer has to check. Official six-digit city numbers of state bodies (42-34-10) are not personal and are left as they are.
"""
import re

PHONE = re.compile(r"(?<![\d+])(?:\+?7|8)[\s\-().]*\d{3}[\s\-().]*\d{3}[\s\-.]*\d{2}[\s\-.]*\d{2}(?!\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
TWELVE = re.compile(r"(?<!\d)\d{12}(?!\d)")
CARD = re.compile(r"(?<!\d)(?:\d[ -]?){15}\d(?!\d)")
LABELLED_IIN = re.compile(r"(?i)(иин|жсн|iin)\s*[:№#-]?\s*\d{12}")


def _luhn(digits: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def is_iin(number: str) -> bool:
    """An IIN starts with a birth date (YYMMDD) and a century/sex digit 1-6; a BIN has 4, 5 or 6 in the fifth place."""
    month, day, century = int(number[2:4]), int(number[4:6]), number[6]
    return number[4] in "0123" and 1 <= month <= 12 and 1 <= day <= 31 and century in "123456"


def mask(text: str) -> str:
    """The text with personal identifiers replaced by <email>, <phone>, <card>, <iin>."""
    if not text:
        return text
    text = EMAIL.sub("<email>", text)
    text = CARD.sub(lambda m: "<card>" if _luhn(re.sub(r"\D", "", m.group(0))) else m.group(0), text)
    text = LABELLED_IIN.sub(lambda m: m.group(1) + " <iin>", text)
    text = TWELVE.sub(lambda m: "<iin>" if is_iin(m.group(0)) else m.group(0), text)
    return PHONE.sub("<phone>", text)


def mask_messages(messages: list[dict]) -> list[dict]:
    """Chat messages for a model, each text masked (new list, the input is not changed)."""
    return [{**m, "content": mask(m["content"])} if isinstance(m.get("content"), str) else m for m in messages]
