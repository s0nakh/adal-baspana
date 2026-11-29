"""Regression tests: every flag of the brief and every risk level, plus offers versus mentions.

These texts are SYNTHETIC test fixtures written for the rules, not data and not part of any metric.
"""
from dataclasses import replace

from adal.match import load_registry
from adal.pipeline import check

REGISTRY = load_registry()
TERRA = next(c for c in REGISTRY if c.complex_id == "AKT-TERRA-NOVA")          # building, no permit (official list)
GREEN = replace(TERRA, complex_id="TEST-GREEN", names=("Тестовый Квартал",), basis_status="permit", developer="ABK Stroy")
WITH_GREEN = REGISTRY + [GREEN]


def run(text, registry=REGISTRY, date="2026-11-29"):
    return check(text, published_at=date, registry=registry)


def test_early_booking_offer_is_flagged_and_red():
    p = run("ЖК Terra Nova, 39 мкр. Внесите бронь 500 000 тг и закрепите квартиру за собой.")
    assert "early_booking" in p["flags"] and p["risk"] == "red"


def test_free_booking_without_money_is_not_flagged():
    p = run("ЖК Terra Nova, 39 мкр. Бронь бесплатная, деньги не принимаем до разрешения акимата.")
    assert "early_booking" not in p["flags"] and p["risk"] == "yellow"


def test_warning_article_mentioning_booking_is_not_flagged():
    p = run("ЖК Terra Nova. В статье говорится, что бронь опасна: не вносите деньги без разрешения.")
    assert "early_booking" not in p["flags"]


def test_direct_installment_offer_is_flagged():
    assert "direct_installment" in run("ЖК Terra Nova: рассрочка от застройщика 0% на 24 месяца, первоначальный взнос 30%.")["flags"]


def test_installment_refused_is_not_flagged():
    p = run("ЖК Terra Nova: только ипотека через банк, рассрочки нет.")
    assert "direct_installment" not in p["flags"]


def test_preliminary_contract_is_flagged():
    assert "preliminary_contract" in run("ЖК Terra Nova: оформим предварительный договор купли-продажи сегодня.")["flags"]


def test_share_scheme_is_flagged():
    assert "share_scheme" in run("ЖК Terra Nova: долевое участие, заключаем инвестиционный договор с покупателем.")["flags"]


def test_price_anomaly_is_flagged_with_calculation_evidence():
    p = run("ЖК Terra Nova, 39 мкр. Цена всего 150 000 тг за м², торопитесь.")
    assert "price_anomaly" in p["flags"]
    calc = next(e for e in p["evidence"] if e["flag"] == "price_anomaly")
    assert calc["type"] == "calculation" and calc["value"]["price_kzt_m2"] == 150000 and calc["quote"] in "Цена всего 150 000 тг за м², торопитесь."


def test_normal_price_is_not_anomaly():
    assert "price_anomaly" not in run("ЖК Terra Nova, 39 мкр. Цена 420 000 тг за м².")["flags"]


def test_developer_mismatch_is_flagged():
    p = run("ЖК Terra Nova, 39 мкр. Застройщик: ТОО «Алем Строй». Квартиры в продаже.")
    assert "developer_mismatch" in p["flags"] and p["risk"] in ("yellow", "red")


def test_same_developer_is_not_mismatch():
    assert "developer_mismatch" not in run("ЖК Terra Nova, 39 мкр. Застройщик: ABK Stroy. Квартиры в продаже.")["flags"]


def test_unknown_object_and_insufficient_data():
    p = run("ЖК Вымышленный Парк: квартиры у моря, звоните.")
    assert p["match_status"] == "not_found" and "unknown_object" in p["flags"] and p["risk"] == "insufficient_data"


def test_completed_house_is_not_applicable():
    dostyk = next(c for c in REGISTRY if c.construction_status == "completed" and "КОНФЛИКТ" not in c.document_ref and c.basis_status == "permit")
    p = run(f"ЖК {dostyk.names[0]}: продаётся квартира, дом сдан.")
    assert "completed" in p["flags"] and p["risk"] == "not_applicable"


def test_permit_without_schemes_is_green():
    p = run("ЖК Тестовый Квартал: квартиры по договору долевого участия с разрешением акимата.", WITH_GREEN)
    assert p["risk"] in ("green", "yellow")
    assert run("ЖК Тестовый Квартал: квартиры в продаже, звоните.", WITH_GREEN)["risk"] == "green"


def test_every_text_quote_is_an_exact_substring():
    text = "ЖК Terra Nova. Внесите бронь 500 000 тг. Рассрочка от застройщика. Цена 150 000 тг за м²."
    for e in run(text)["evidence"]:
        if e["type"] in ("text", "calculation"):
            assert e["quote"] in text
