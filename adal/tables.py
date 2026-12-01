"""Rows of a file a specialist brings: Excel (.xlsx), CSV saved from Excel, a JSON array or JSONL. Standard library only.

Each row comes back with its line number (the Excel or CSV row, or the JSONL line) so errors point to the place in the file.
A row that cannot be read is returned as the exception, not dropped silently.
"""
import csv
import io
import json
import re
import zipfile
from datetime import date, timedelta
from xml.etree import ElementTree

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "rel": "http://schemas.openxmlformats.org/package/2006/relationships"}
MAX_XLSX_BYTES = 2_000_000
MAX_SHEET_XML = 40_000_000            # an unpacked sheet larger than this is refused (zip bomb guard)
EXCEL_EPOCH = date(1899, 12, 30)
CELL_REF = re.compile(r"([A-Z]+)(\d+)")
HEADER_SEARCH_ROWS = 6

Row = tuple[int, "dict | Exception"]


def _column_index(letters: str) -> int:
    index = 0
    for ch in letters:
        index = index * 26 + (ord(ch) - 64)
    return index - 1


def excel_date(value) -> str:
    """'45991' or 45991.0 (an Excel date serial) -> '2025-11-30'; anything else is returned as text."""
    text = str(value).strip()
    try:
        number = float(text)
    except ValueError:
        return text
    if 20000 <= number <= 80000:
        return (EXCEL_EPOCH + timedelta(days=int(number))).isoformat()
    return text


def _xlsx_rows(raw: bytes) -> list[Row]:
    if len(raw) > MAX_XLSX_BYTES:
        return [(1, ValueError("file larger than 2 MB"))]
    try:
        book = zipfile.ZipFile(io.BytesIO(raw))
        names = set(book.namelist())
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            root = ElementTree.fromstring(book.read("xl/sharedStrings.xml"))
            shared = ["".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")) for si in root.findall("m:si", NS)]
        sheet = _first_sheet(book, names)
        if book.getinfo(sheet).file_size > MAX_SHEET_XML:
            return [(1, ValueError("sheet too large"))]
        root = ElementTree.fromstring(book.read(sheet))
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError) as error:
        return [(1, error)]
    table: list[tuple[int, list[str]]] = []
    for row in root.iter(f"{{{NS['m']}}}row"):
        cells: dict[int, str] = {}
        for cell in row.findall("m:c", NS):
            ref = CELL_REF.match(cell.get("r", ""))
            column = _column_index(ref.group(1)) if ref else len(cells)
            kind, value = cell.get("t"), cell.find("m:v", NS)
            if kind == "s" and value is not None and value.text and value.text.isdigit() and int(value.text) < len(shared):
                cells[column] = shared[int(value.text)]
            elif kind == "inlineStr":
                cells[column] = "".join(t.text or "" for t in cell.iter(f"{{{NS['m']}}}t"))
            elif value is not None and value.text is not None:
                cells[column] = value.text
        if cells:
            width = max(cells) + 1
            table.append((int(row.get("r") or len(table) + 1), [cells.get(i, "").strip() for i in range(width)]))
    return _records(table)


def _records(table: list[tuple[int, list[str]]]) -> list[Row]:
    """Records keyed by the header row. A title line above the table ("Объявления за ноябрь") or empty lines are skipped:
    the header is the first of the first rows with at least two filled cells."""
    filled = [(n, cells) for n, cells in table if any(c.strip() for c in cells)]
    head = next((i for i, (_, cells) in enumerate(filled[:HEADER_SEARCH_ROWS]) if sum(1 for c in cells if c.strip()) >= 2), 0)
    if not filled:
        return []
    keys = [h.strip() for h in filled[head][1]]
    out: list[Row] = []
    for number, values in filled[head + 1:]:
        record = {keys[i]: values[i].strip() for i in range(min(len(keys), len(values))) if keys[i]}
        if any(v for v in record.values()):
            out.append((number, record))
    return out


def _first_sheet(book: zipfile.ZipFile, names: set[str]) -> str:
    """The first sheet in workbook order (not always sheet1.xml)."""
    try:
        workbook = ElementTree.fromstring(book.read("xl/workbook.xml"))
        first = workbook.find("m:sheets/m:sheet", NS)
        rel_id = first.get(f"{{{NS['r']}}}id") if first is not None else None
        rels = ElementTree.fromstring(book.read("xl/_rels/workbook.xml.rels"))
        for rel in rels.findall("rel:Relationship", NS):
            if rel.get("Id") == rel_id:
                target = rel.get("Target", "").lstrip("/")
                path = target if target.startswith("xl/") else "xl/" + target
                if path in names:
                    return path
    except (KeyError, ElementTree.ParseError):
        pass
    sheets = sorted(n for n in names if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"))
    if not sheets:
        raise KeyError("no worksheet")
    return sheets[0]


def _text_rows(text: str) -> list[Row]:
    text = text.lstrip("﻿")
    head = text.lstrip()[:1]
    if head == "[":
        try:
            data = json.loads(text)
        except ValueError as error:
            return [(1, error)]
        return [(i, row if isinstance(row, dict) else TypeError("not an object")) for i, row in enumerate(data, start=1)]
    if head == "{":
        out: list[Row] = []
        for number, line in enumerate(text.splitlines(), start=1):
            if line.strip():
                try:
                    row = json.loads(line)
                    out.append((number, row if isinstance(row, dict) else TypeError("not an object")))
                except ValueError as error:
                    out.append((number, error))
        return out
    text = text.replace("\x00", "")
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    try:
        table = [(n, row) for n, row in enumerate(csv.reader(io.StringIO(text), dialect=dialect), start=1)]
    except csv.Error as error:
        return [(1, error)]
    return _records(table)


def read_rows(data: "bytes | str") -> list[Row]:
    """Rows of an .xlsx, CSV, JSON or JSONL file given as bytes (as uploaded) or text."""
    if isinstance(data, bytes):
        if data[:2] == b"PK":
            return _xlsx_rows(data)
        try:
            data = data.decode("utf-8-sig")
        except UnicodeDecodeError:          # CSV saved by Excel on Windows in Russian locale
            data = data.decode("cp1251", errors="replace")
    return _text_rows(data)


def pick(row: dict, keys: tuple[str, ...]):
    """The first non-empty value under any of the given column names (case and spaces ignored)."""
    lowered = {str(k).strip().lower(): v for k, v in row.items()}
    return next((lowered[k] for k in keys if lowered.get(k) not in (None, "")), None)
