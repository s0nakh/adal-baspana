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


def validate(entry: dict, require_link: bool = True) -> dict:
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
    if require_link and not LINK.search(row["source_ref"]):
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


# ---- whole-registry import (an Excel or CSV file from the department) ----
COLUMN_ALIASES = {
    "complex_id": ("complex_id", "id", "код", "код жк", "идентификатор"),
    "name_variants": ("name_variants", "name", "название", "наименование", "название жк", "жк", "атауы"),
    "address_or_plot": ("address_or_plot", "address", "адрес", "адрес или участок", "мекенжай"),
    "developer": ("developer", "застройщик", "құрылысшы"),
    "developer_bin": ("developer_bin", "bin", "бин", "бин застройщика", "бсн"),
    "construction_status": ("construction_status", "стадия", "статус строительства", "стадия строительства"),
    "basis_status": ("basis_status", "основание", "разрешение", "основание продажи", "статус разрешения"),
    "valid_from": ("valid_from", "действует с", "дата начала", "с даты", "дата"),
    "valid_to": ("valid_to", "действует по", "дата окончания", "по дату"),
    "source_ref": ("source_ref", "источник", "ссылка", "дереккөз"),
    "document_ref": ("document_ref", "документ", "основание (документ)", "номер документа", "примечание"),
}
STAGE_WORDS = {"строится": "building", "строящийся": "building", "салынып жатыр": "building", "сдан": "completed", "введен": "completed",
               "введён": "completed", "пайдалануға берілген": "completed", "проблемный": "problem", "неизвестно": "unknown", "": "unknown"}
BASIS_WORDS = {"разрешение": "permit", "есть разрешение": "permit", "разрешение акимата": "permit", "гарантия": "guarantee",
               "гарантия кжк": "guarantee", "есть гарантия": "guarantee", "нет разрешения": "confirmed_absent", "без разрешения": "confirmed_absent",
               "отсутствует": "confirmed_absent", "рұқсат жоқ": "confirmed_absent", "неизвестно": "unknown", "": "unknown"}
RU_DATE = re.compile(r"^(\d{1,2})[./-](\d{1,2})[./-](\d{4})$")
ISO_LIKE = re.compile(r"^(\d{4})[./](\d{1,2})[./](\d{1,2})$")
BACKUP_PATH = REGISTRY_PATH.with_name("registry_backup.csv")
MAX_IMPORT_ROWS = 2000


def _iso(value) -> str:
    from adal.tables import excel_date
    text = excel_date(value or "")
    iso = ISO_LIKE.match(text)
    if iso:
        return f"{iso.group(1)}-{int(iso.group(2)):02d}-{int(iso.group(3)):02d}"
    match = RU_DATE.match(text)
    return f"{match.group(3)}-{int(match.group(2)):02d}-{int(match.group(1)):02d}" if match else text[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", text) else text


def _plain(name: str) -> str:
    """'ЖК «Centrium»' and 'centrium' are the same complex."""
    return re.sub(r"^(жк|тк|жилой комплекс)\s+", "", re.sub(r"[«»\"'“”]", "", name.lower())).strip()


def _entry(raw: dict, today: str, known_ids: dict[str, str]) -> dict:
    from adal.tables import pick
    entry = {field: str(pick(raw, aliases) or "").strip() for field, aliases in COLUMN_ALIASES.items()}
    entry["construction_status"] = STAGE_WORDS.get(entry["construction_status"].lower(), entry["construction_status"].lower())
    entry["basis_status"] = BASIS_WORDS.get(entry["basis_status"].lower(), entry["basis_status"].lower())
    entry["valid_from"] = _iso(entry["valid_from"]) or today
    entry["valid_to"] = _iso(entry["valid_to"])
    entry["name_variants"] = entry["name_variants"].replace(";", "|")
    if not entry["complex_id"] and entry["name_variants"]:
        entry["complex_id"] = known_ids.get(_plain(entry["name_variants"].split("|")[0])) or _slug(entry["name_variants"].split("|")[0])
    if not entry["source_ref"]:
        entry["source_ref"] = f"файл отдела строительства, импорт {today}"
    return entry


def pick_value(raw: dict, aliases: tuple[str, ...]):
    from adal.tables import pick
    return pick(raw, aliases)


def import_registry(data, mode: str = "merge", dry_run: bool = False, path: Path = REGISTRY_PATH, today: str | None = None) -> dict:
    """A whole registry from an .xlsx/CSV/JSON file. All rows are checked first; nothing is written if any row is wrong.

    merge: every row goes through the same versioning as a single edit (history kept, identical rows skipped).
    replace: the file becomes the registry; the previous one is kept in registry_backup.csv and can be restored.
    """
    from adal.tables import read_rows
    if mode not in ("merge", "replace"):
        raise EditError("mode: merge или replace")
    today = today or date.today().isoformat()
    parsed, errors = [], []
    current_rows = _read(path) if path.exists() else []
    known_ids = {_plain(n): r["complex_id"] for r in current_rows for n in r["name_variants"].split("|") if n.strip()}
    for number, raw in read_rows(data)[:MAX_IMPORT_ROWS]:
        if isinstance(raw, Exception):
            errors.append(f"строка {number}: файл не читается ({type(raw).__name__})")
            continue
        try:
            entry = _entry(raw, today, known_ids)
            given = {k for k, aliases in COLUMN_ALIASES.items() if str(pick_value(raw, aliases) or "").strip()}
            parsed.append((validate(entry, require_link=False), given))
        except EditError as error:
            errors.append(f"строка {number}: {error}")
    if not parsed and not errors:
        errors.append("в файле нет строк реестра: нужна строка заголовков и хотя бы одна запись")
    rows = [] if mode == "replace" else current_rows
    counts = {"added": 0, "versioned": 0, "unchanged": 0}
    seen = set()
    for row, given in sorted(parsed, key=lambda pair: (pair[0]["complex_id"], pair[0]["valid_from"])):
        key = (row["complex_id"], row["valid_from"])
        if key in seen:
            errors.append(f"{row['complex_id']}: две записи с датой {row['valid_from']}")
            continue
        seen.add(key)
        same = [r for r in rows if r["complex_id"] == row["complex_id"]]
        if same:   # what the file leaves out is carried over from the latest record, names are merged
            latest = max(same, key=lambda r: r["valid_from"])
            for key in ("address_or_plot", "developer", "developer_bin", "document_ref"):
                if key not in given:
                    row[key] = latest.get(key, row[key])
            names = latest["name_variants"].split("|") + [n for n in row["name_variants"].split("|") if _plain(n) not in {_plain(m) for m in latest["name_variants"].split("|")}]
            row["name_variants"] = "|".join(n for n in names if n)
        twin = next((r for r in same if r["valid_from"] == row["valid_from"]), None)
        # only what the file states is compared: a shorter department file does not contradict a richer record
        compare = [k for k in FIELDS if k not in ("valid_to", "source_ref", "complex_id", "valid_from", "name_variants") and (k in given or k in ("construction_status", "basis_status"))]
        if twin and all(twin.get(k, "") == row[k] for k in compare):
            counts["unchanged"] += 1
            continue
        if twin:
            errors.append(f"{row['complex_id']}: запись на {row['valid_from']} уже есть с другими данными; новая версия нужна с более поздней датой")
            continue
        open_rows = [r for r in same if not r["valid_to"]]
        if open_rows and not row["valid_to"]:
            current = open_rows[-1]
            if row["valid_from"] < current["valid_from"]:
                errors.append(f"{row['complex_id']}: дата {row['valid_from']} раньше действующей записи {current['valid_from']}")
                continue
            current["valid_to"] = row["valid_from"]
        rows.append(row)
        counts["versioned" if same else "added"] += 1
    result = {"mode": mode, "rows": len(parsed), **counts, "complexes": len({r["complex_id"] for r in rows}), "errors": errors[:20],
              "applied": False}
    if errors or dry_run:
        return result
    if mode == "replace" and path.exists():
        BACKUP_PATH.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    _write(path, rows)
    result["applied"] = True
    return result


def restore_backup(path: Path = REGISTRY_PATH) -> bool:
    """Put back the registry saved before the last replace."""
    if not BACKUP_PATH.exists():
        return False
    path.write_text(BACKUP_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    BACKUP_PATH.unlink()
    return True
