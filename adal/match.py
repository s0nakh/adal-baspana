"""Registry loading and complex matching (names, transliteration, validity dates)."""
import csv
import re
import unicodedata
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from adal import state

REGISTRY_PATH = state.path("registry.csv")
MIN_NAME_LEN = 4
KK_TO_RU = str.maketrans({"ә": "а", "ғ": "г", "қ": "к", "ң": "н", "ө": "о", "ұ": "у", "ү": "у", "һ": "х", "і": "и", "ё": "е"})
COMPLEX_SUFFIX = re.compile(r"\b[A-Z][A-Za-z-]+\s+(?:Residence|Residences|Towers?|Plaza|Hills|Park|Town|City|Village|Terrace|Avenue)\b"
                            r"|[А-ЯЁӘҒҚҢӨҰҮІ][а-яёәғқңөұүһі-]+\s+(?:Резиденс|Тауэрс?|Плаза|Хиллс|Парк|Таун|Сити|Террас+а)")
COMPLEX_MARKERS = re.compile(r"\bжк\b|тұрғын үй кешен|жилой комплекс|\bтүк\b|\bтк\b", re.IGNORECASE)


def compact(text: str) -> str:
    """Lowercase, fold Kazakh letters and diacritics, q->k, drop everything except letters/digits."""
    text = text.lower().translate(KK_TO_RU)
    text = "".join(ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch))
    text = text.replace("q", "k")
    return re.sub(r"[^a-zа-я0-9]", "", text)


@dataclass(frozen=True)
class Complex:
    complex_id: str
    names: tuple[str, ...]
    address: str
    developer: str
    developer_bin: str
    construction_status: str
    basis_status: str
    valid_from: str
    valid_to: str
    source_ref: str
    document_ref: str

    def valid_on(self, day: date) -> bool:
        iso = day.isoformat()
        return self.valid_from <= iso and (not self.valid_to or iso < self.valid_to)


@dataclass(frozen=True)
class MatchResult:
    status: str  # matched | not_found | insufficient_data
    complex: Complex | None
    confidence: float
    mention: str


def load_registry(path: Path = REGISTRY_PATH) -> list[Complex]:
    with open(path, encoding="utf-8", newline="") as handle:
        return [
            Complex(
                complex_id=row["complex_id"],
                names=tuple(n for n in row["name_variants"].split("|") if n),
                address=row["address_or_plot"],
                developer=row["developer"],
                developer_bin=row["developer_bin"],
                construction_status=row["construction_status"],
                basis_status=row["basis_status"],
                valid_from=row["valid_from"],
                valid_to=row["valid_to"],
                source_ref=row["source_ref"],
                document_ref=row["document_ref"],
            )
            for row in csv.DictReader(handle)
        ]


def match_complex(text: str, registry: list[Complex]) -> MatchResult:
    haystack = compact(text)
    hits: dict[str, tuple[Complex, str]] = {}
    for item in registry:
        for name in item.names:
            key = compact(name)
            if len(key) >= MIN_NAME_LEN and key in haystack:
                hits[item.complex_id] = (item, name)
                break
    if len(hits) == 1:
        item, name = next(iter(hits.values()))
        return MatchResult("matched", item, 1.0, name)
    if len(hits) > 1:
        return MatchResult("insufficient_data", None, 0.0, "ambiguous")
    if COMPLEX_MARKERS.search(text) or COMPLEX_SUFFIX.search(text):
        return MatchResult("not_found", None, 0.0, "")
    return MatchResult("insufficient_data", None, 0.0, "")
