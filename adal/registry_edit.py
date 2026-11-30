"""Specialist edits of the registry and drafts from official notices.

Edits never overwrite history: a changed status closes the open row of the complex (valid_to = new valid_from) and appends a new
row, so an old advertisement is still judged by the record that was valid on its date (brief, section 5.1).
Notice drafts: names in «quotes» are taken by rule; KazLLM may add names, but every name must occur verbatim in the notice.
"""
import csv
import io
import json
import re
from datetime import date
from pathlib import Path

from adal.llm import LlmConfig, LlmUnavailable, chat
from adal.match import REGISTRY_PATH, Complex, compact, load_registry

FIELDS = ["complex_id", "name_variants", "address_or_plot", "developer", "developer_bin", "construction_status", "basis_status",
          "valid_from", "valid_to", "source_ref", "document_ref"]
CONSTRUCTION = ("building", "problem", "completed", "unknown")
BASIS = ("permit", "guarantee", "confirmed_absent", "unknown")
ID = re.compile(r"^[A-Z0-9][A-Z0-9-]{2,40}$")
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LINK = re.compile(r"https?://\S+")
QUOTED = re.compile(r"[«\"“]([^»\"”\n]{2,40})[»\"”]")
ABSENT = re.compile(r"отсутстви\w* разрешени|без разрешени|не имеющ\w* разрешени|стать\w* 320|рұқсатсыз|рұқсаты жоқ", re.IGNORECASE)
BUILDING = re.compile(r"незаверш|недостро|строящ|салынып жатқан|аяқталмаған", re.IGNORECASE)


class EditError(ValueError):
    """A specialist input that cannot be saved; the message is shown to the specialist."""


def _clean(value) -> str:
    return " ".join(str(value or "").split())[:400]


def validate(entry: dict) -> dict:
    row = {key: _clean(entry.get(key, "")) for key in FIELDS}
    row["complex_id"] = row["complex_id"].upper()
    names = [n.strip() for n in row["name_variants"].split("|") if n.strip()]
    row["name_variants"] = "|".join(names)
    for key in ("address_or_plot", "developer", "developer_bin"):
        row[key] = row[key] or "unknown"
    problems = []
    if not ID.match(row["complex_id"]):
        problems.append("complex_id: латиница, цифры и дефис, например AKT-NEW-PARK")
    if not names or any(len(n) < 3 for n in names):
        problems.append("name_variants: хотя бы одно название от 3 знаков, варианты через |")
    if row["construction_status"] not in CONSTRUCTION:
        problems.append("construction_status: " + ", ".join(CONSTRUCTION))
    if row["basis_status"] not in BASIS:
        problems.append("basis_status: " + ", ".join(BASIS))
    if not DAY.match(row["valid_from"]):
        problems.append("valid_from: дата ГГГГ-ММ-ДД")
    if row["valid_to"] and (not DAY.match(row["valid_to"]) or row["valid_to"] <= row["valid_from"]):
        problems.append("valid_to: пусто или дата позже valid_from")
    if not LINK.search(row["source_ref"]):
        problems.append("source_ref: ссылка на первоисточник и дата обращения")
    if row["developer_bin"] != "unknown" and not re.fullmatch(r"\d{12}", row["developer_bin"]):
        problems.append("developer_bin: 12 цифр или пусто")
    if problems:
        raise EditError("; ".join(problems))
    return row


def _read(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _write(path: Path, rows: list[dict]) -> None:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows({key: row.get(key, "") for key in FIELDS} for row in rows)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(buffer.getvalue(), encoding="utf-8")
    tmp.replace(path)


def save(entry: dict, path: Path = REGISTRY_PATH) -> dict:
    """Validate and store; returns {"action": added|versioned|unchanged, "complex_id", "closed": previous valid_to or None}."""
    row = validate(entry)
    rows = _read(path)
    same = [r for r in rows if r["complex_id"] == row["complex_id"]]
    open_rows = [r for r in same if not r["valid_to"]]
    if open_rows:
        current = open_rows[-1]
        keys = [k for k in FIELDS if k not in ("valid_from", "valid_to")]
        if all(current.get(k, "") == row[k] for k in keys):
            return {"action": "unchanged", "complex_id": row["complex_id"], "closed": None}
        if row["valid_from"] <= current["valid_from"]:
            raise EditError(f"valid_from должна быть позже {current['valid_from']}: прежняя запись не перезаписывается")
        current["valid_to"] = row["valid_from"]
    rows.append(row)
    _write(path, rows)
    return {"action": "versioned" if same else "added", "complex_id": row["complex_id"], "closed": row["valid_from"] if open_rows else None}


def _slug(name: str) -> str:
    latin = name.upper().translate(str.maketrans("АӘБВГҒДЕЁЖЗИЙКҚЛМНҢОӨПРСТУҰҮФХҺЦЧШЩЪЫІЬЭЮЯ",
                                                 "AABVGGDEEJZIIKKLMNNOOPRSTUUUFHHCCSSIYIIEUA"))
    return "AKT-" + "-".join(re.findall(r"[A-Z0-9]+", latin))[:30]


def _llm_names(text: str, config: LlmConfig | None) -> list[str]:
    if not (config and config.api_key):
        return []
    prompt = ("Из официального сообщения выпиши названия жилых комплексов, ровно как они написаны в тексте. "
              "Ответь только JSON-массивом строк, без пояснений. Если названий нет, ответь [].")
    try:
        raw = chat(config, [{"role": "system", "content": prompt}, {"role": "user", "content": text[:6000]}], retries=1)
    except LlmUnavailable:
        return []
    match = re.search(r"\[.*\]", raw, re.DOTALL)
    try:
        names = json.loads(match.group(0)) if match else []
    except ValueError:
        return []
    return [n.strip() for n in names if isinstance(n, str)]


def notice_drafts(text: str, source_url: str, published: str, registry: list[Complex] | None = None,
                  llm: LlmConfig | None = None) -> dict:
    """Registry drafts from an official notice. Nothing is saved: the specialist reviews and saves each draft."""
    registry = registry if registry is not None else load_registry()
    names = list(dict.fromkeys(m.group(1).strip() for m in QUOTED.finditer(text)))
    model = [n for n in _llm_names(text, llm) if n and n in text and n not in names]   # code check: verbatim in the notice
    status = "confirmed_absent" if ABSENT.search(text) else "unknown"
    stage = "building" if BUILDING.search(text) else "unknown"
    known = {compact(n): c for c in registry for n in c.names}
    day = published if DAY.match(published or "") else date.today().isoformat()
    drafts = []
    for name in names + model:
        existing = known.get(compact(name))
        drafts.append({"name": name, "found_by": "rule" if name in names else "kazllm", "existing": existing.complex_id if existing else None,
                       "draft": {"complex_id": existing.complex_id if existing else _slug(name), "name_variants": "|".join(existing.names) if existing else name,
                                 "address_or_plot": existing.address if existing else "unknown", "developer": existing.developer if existing else "unknown",
                                 "developer_bin": existing.developer_bin if existing else "unknown", "construction_status": stage if stage != "unknown" else (existing.construction_status if existing else "unknown"),
                                 "basis_status": status, "valid_from": day, "valid_to": "",
                                 "source_ref": f"{source_url} (accessed {date.today().isoformat()})" if source_url else "", "document_ref": ""}})
    return {"drafts": drafts, "basis": status, "stage": stage, "model_used": bool(llm and llm.api_key)}
