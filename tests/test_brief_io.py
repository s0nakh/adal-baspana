"""The brief's run contract (section 5): `adal check --listings --registry --prices --out` with the card fields price_kzt, area_m2, district_id."""
import json

from adal.__main__ import main
from adal.pipeline import check
from adal.signals import median_for, read_prices

PRICES_CSV = """district_id,month,median_kzt_m2,observation_period,observations,source_or_method
AKTAU-14MKR,2026-10,500000,2026-10,30,test
AKTAU-14MKR,2026-09,500000,2026-09,30,test
AKTAU-CITY,2026-10,300000,2026-10,n/a,test
"""


def write(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_median_uses_the_12_full_months_before_the_listing_month():
    rows = (("2026-11", 900000, "D"), ("2026-10", 400000, "D"), ("2025-10", 100000, "D"), ("2025-11", 300000, "D"))
    value, ref = median_for("2026-11-15", "D", rows)
    assert value == 350000 and "2025-11..2026-10" in ref          # the listing month and anything older than 12 months are left out


def test_median_is_none_without_data_in_the_window():
    assert median_for("2020-01-10", None, (("2026-10", 400000, "D"),)) is None


def test_district_median_is_preferred_to_the_city(tmp_path):
    rows = read_prices(write(tmp_path, "p.csv", PRICES_CSV))
    assert median_for("2026-11-01", "AKTAU-14MKR", rows)[0] == 500000
    assert median_for("2026-11-01", "UNKNOWN", rows)[0] == 300000


def test_card_price_and_area_give_price_anomaly_with_calculation(tmp_path):
    rows = read_prices(write(tmp_path, "p.csv", PRICES_CSV))
    p = check("ЖК Terra Nova, 2-комнатная квартира, звоните.", published_at="2026-11-10", price_kzt=18_000_000, area_m2=60,
              district_id="AKTAU-14MKR", prices=rows)
    calc = next(e for e in p["evidence"] if e["flag"] == "price_anomaly")
    assert p["price_kind"] == "full" and "price_anomaly" in p["flags"]
    assert calc["value"]["price_kzt_m2"] == 300000 and calc["value"]["median_kzt_m2"] == 500000


def test_price_exactly_at_the_threshold_is_not_an_anomaly(tmp_path):
    rows = read_prices(write(tmp_path, "p.csv", PRICES_CSV))
    p = check("ЖК Terra Nova, квартира.", published_at="2026-11-10", price_kzt=22_500_000, area_m2=60, district_id="AKTAU-14MKR", prices=rows)
    assert "price_anomaly" not in p["flags"]                     # 375 000 = 0.75 * 500 000


def test_monthly_payment_is_not_used_as_the_full_price(tmp_path):
    rows = read_prices(write(tmp_path, "p.csv", PRICES_CSV))
    p = check("ЖК Terra Nova: платёж 150 000 тг в месяц.", published_at="2026-11-10", price_kzt=150000, area_m2=60,
              district_id="AKTAU-14MKR", prices=rows)
    assert p["price_kind"] == "monthly" and "price_anomaly" not in p["flags"]


def test_cli_runs_on_jury_files_with_card_fields_and_bad_rows(tmp_path):
    listings = [
        {"listing_id": 1, "source": "jury", "date": "2026-11-10", "text": "ЖК Terra Nova, квартира 60 м².", "price_kzt": 18000000,
         "area_m2": 60, "address_raw": None, "district_id": "AKTAU-14MKR"},
        {"listing_id": "2", "source": "jury", "date": "not-a-date", "text": "ЖК Вымышленный Парк, звоните."},
        {"listing_id": "3", "text": None},
    ]
    src = write(tmp_path, "l.jsonl", "\n".join(json.dumps(r, ensure_ascii=False) for r in listings) + "\n")
    prices, out = write(tmp_path, "p.csv", PRICES_CSV), tmp_path / "out.jsonl"
    assert main(["check", "--listings", str(src), "--registry", "data/registry.csv", "--prices", str(prices), "--out", str(out)]) == 0
    preds = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
    assert [p["listing_id"] for p in preds] == ["1", "2", "3"]
    assert "price_anomaly" in preds[0]["flags"] and preds[2]["risk"] == "insufficient_data"


def test_registry_evidence_names_the_flag_it_supports():
    from adal.match import load_registry
    done = next(c for c in load_registry() if c.construction_status == "completed" and "КОНФЛИКТ" not in c.document_ref and c.basis_status == "permit")
    p = check(f"ЖК {done.names[0]}: продаётся квартира.", published_at="2026-11-29")
    assert {e["flag"] for e in p["evidence"] if e["type"] == "registry"} == {"completed", "registry"}
    q = check("ЖК Terra Nova, 39 мкр. Застройщик: ТОО «Алем Строй». Квартиры в продаже.", published_at="2026-11-29")
    dev = [e for e in q["evidence"] if e["flag"] == "developer_mismatch"]
    assert {e["type"] for e in dev} == {"text", "registry"}
