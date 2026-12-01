"""A whole registry from the department's Excel or CSV file: checked first, history kept, a replace can be undone."""
import shutil
from pathlib import Path

import pytest

from adal import registry_edit
from adal.registry_edit import import_registry, restore_backup
from adal.tables import read_rows
from adal.upload import parse_jsonl
from adal.match import load_registry
from adal.xlsx import build_xlsx

ROOT = Path(__file__).resolve().parent.parent
HEADER = ["Название", "Застройщик", "Стадия", "Основание", "Действует с", "Источник"]


@pytest.fixture()
def registry(tmp_path, monkeypatch):
    target = tmp_path / "registry.csv"
    shutil.copy(ROOT / "data" / "registry.csv", target)
    monkeypatch.setattr(registry_edit, "BACKUP_PATH", tmp_path / "registry_backup.csv")
    return target


def test_excel_file_is_read_with_its_header():
    data = build_xlsx({"Реестр": [HEADER, ["ЖК Новый Берег", "ТОО Берег", "строится", "нет разрешения", "30.11.2026", ""]]})
    (number, row), = read_rows(data)
    assert number == 2 and row["Название"] == "ЖК Новый Берег"


def test_excel_listings_are_checked_like_jsonl():
    data = build_xlsx({"Объявления": [["Номер", "Текст объявления"], ["E1", "ЖК Centrium, рассрочка без %, взнос 30%"]]})
    items, errors = parse_jsonl(data, load_registry(), now="2026-12-01T00:00:00+00:00")
    assert errors == [] and items[0]["prediction"]["risk"] == "red"


def test_merge_adds_a_new_complex_and_keeps_history(registry):
    data = build_xlsx({"Реестр": [HEADER, ["Новый Берег", "ТОО Берег", "строится", "нет разрешения", "30.11.2026", ""]]})
    result = import_registry(data, "merge", path=registry, today="2026-12-01")
    assert result["applied"] and result["added"] == 1 and result["errors"] == []
    assert "Новый Берег" in registry.read_text(encoding="utf-8")


def test_a_wrong_row_stops_the_whole_import(registry):
    before = registry.read_text(encoding="utf-8")
    table = "Название;Стадия;Основание;Действует с\nНовый Берег;строится;нет разрешения;2026-11-30\nX;летает;разрешение;2026-11-30\n"
    result = import_registry(table, "merge", path=registry, today="2026-12-01")
    assert not result["applied"] and any("строка 3" in e for e in result["errors"])
    assert registry.read_text(encoding="utf-8") == before


def test_replace_can_be_undone(registry):
    before = registry.read_text(encoding="utf-8")
    table = "complex_id,name_variants,construction_status,basis_status,valid_from,source_ref\nAKT-ONE,Один Дом,building,permit,2026-11-01,https://homeportal.kz/\n"
    assert import_registry(table, "replace", path=registry)["complexes"] == 1
    assert restore_backup(path=registry) and registry.read_text(encoding="utf-8") == before


def test_dry_run_writes_nothing(registry):
    before = registry.read_text(encoding="utf-8")
    result = import_registry("Название;Действует с\nНовый Берег;2026-11-30\n", "merge", dry_run=True, path=registry)
    assert result["added"] == 1 and not result["applied"] and registry.read_text(encoding="utf-8") == before


def test_a_shorter_department_row_for_a_known_complex_is_not_a_conflict(registry):
    table = "Название;Застройщик;Стадия;Основание;Действует с\nЖК «Centrium»;Alan Development;строится;нет разрешения;02.09.2026\n"
    result = import_registry(table, "merge", path=registry)
    assert result["errors"] == [] and result["unchanged"] == 1


def test_a_new_status_for_a_known_complex_becomes_a_new_version(registry):
    table = "Название;Стадия;Основание;Действует с\nCentrium;строится;разрешение;01.12.2026\n"
    result = import_registry(table, "merge", path=registry)
    assert result["applied"] and result["versioned"] == 1
    rows = [r for r in registry.read_text(encoding="utf-8").splitlines() if r.startswith("AKT-CENTRIUM")]
    assert len(rows) == 2 and "Alan Development" in rows[-1]   # the developer is carried over, history is kept


def test_an_ad_is_judged_by_the_registry_version_valid_on_its_date():
    from adal.pipeline import check
    from adal.match import load_registry
    registry = load_registry()
    before = check("ЖК Adal Town: продаётся квартира.", published_at="2026-11-29", registry=registry)
    after = check("ЖК Adal Town: продаётся квартира.", published_at="2026-12-01", registry=registry)
    basis = lambda p: {e["field"]: e["value"] for e in p["evidence"] if e["type"] == "registry"}.get("basis_status")  # noqa: E731
    assert basis(before) == "unknown" and basis(after) == "permit"
