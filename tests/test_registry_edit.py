"""Specialist registry edits keep history; notice drafts come from the notice text itself."""
import shutil

import pytest

from adal.match import REGISTRY_PATH, load_registry
from adal.registry_edit import EditError, notice_drafts, save

NOTICE = ("В социальных сетях выявлены факты продажи квартир в недостроенных жилых комплексах «Centrium», «SK Towers», «Ырыс», "
          "«Batys Park», «Noya», «ESG Plaza» и «Taras». В отношении организаций-застройщиков приняты меры в соответствии со статьей 320 "
          "Кодекса об административных правонарушениях в связи с отсутствием разрешения.")


@pytest.fixture()
def registry_copy(tmp_path):
    path = tmp_path / "registry.csv"
    shutil.copy(REGISTRY_PATH, path)
    return path


def entry(**over):
    base = {"complex_id": "AKT-NEW-PARK", "name_variants": "New Park|Нью Парк", "construction_status": "building", "basis_status": "unknown",
            "valid_from": "2026-11-30", "source_ref": "https://www.gov.kz/org/mangystau-str (accessed 2026-11-30)"}
    return {**base, **over}


def test_new_complex_is_added(registry_copy):
    assert save(entry(), registry_copy)["action"] == "added"
    assert any(c.complex_id == "AKT-NEW-PARK" for c in load_registry(registry_copy))


def test_status_change_closes_the_old_row_instead_of_overwriting(registry_copy):
    save(entry(), registry_copy)
    result = save(entry(basis_status="permit", valid_from="2026-12-15"), registry_copy)
    rows = [c for c in load_registry(registry_copy) if c.complex_id == "AKT-NEW-PARK"]
    assert result["action"] == "versioned" and len(rows) == 2
    assert rows[0].valid_to == "2026-12-15" and rows[1].basis_status == "permit" and rows[1].valid_to == ""


def test_same_data_is_not_duplicated(registry_copy):
    save(entry(), registry_copy)
    assert save(entry(), registry_copy)["action"] == "unchanged"


def test_backdated_change_is_refused(registry_copy):
    save(entry(), registry_copy)
    with pytest.raises(EditError):
        save(entry(basis_status="permit", valid_from="2026-11-01"), registry_copy)


def test_record_without_source_link_is_refused(registry_copy):
    with pytest.raises(EditError):
        save(entry(source_ref="сказали по телефону"), registry_copy)


def test_notice_drafts_take_names_from_the_text_and_mark_known_ones():
    result = notice_drafts(NOTICE, "https://www.gov.kz/org/mangystau-str/press/news/details/1284574?lang=ru", "2026-09-02")
    names = [d["name"] for d in result["drafts"]]
    assert names == ["Centrium", "SK Towers", "Ырыс", "Batys Park", "Noya", "ESG Plaza", "Taras"]
    assert result["basis"] == "confirmed_absent" and result["stage"] == "building"
    assert next(d for d in result["drafts"] if d["name"] == "Centrium")["existing"] == "AKT-CENTRIUM"
    assert all(d["draft"]["valid_from"] == "2026-09-02" for d in result["drafts"])
