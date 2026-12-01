"""The specialist's file: JSONL from the brief, a JSON array, or a table saved from Excel as CSV."""
from adal.match import load_registry
from adal.upload import parse_jsonl

REGISTRY = load_registry()
NOW = "2026-12-01T00:00:00+00:00"


def test_csv_saved_from_excel_with_russian_headers_is_read():
    table = "\ufeffНомер;Текст объявления;Дата\r\nA1;\"ЖК Centrium, рассрочка без %, взнос 30%\";2026-11-30\r\n"
    items, errors = parse_jsonl(table, REGISTRY, now=NOW)
    assert errors == [] and items[0]["id"] == "u:A1" and items[0]["prediction"]["risk"] == "red"


def test_jsonl_with_a_byte_order_mark_and_other_field_names_is_read():
    items, errors = parse_jsonl('\ufeff{"id": "X1", "post_text": "ЖК Centrium рассрочка 0%"}\n{broken\n', REGISTRY, now=NOW)
    assert [i["id"] for i in items] == ["u:X1"] and len(errors) == 1 and errors[0].startswith("строка 2")
