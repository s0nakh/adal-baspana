"""The brief's own examples through the whole pipeline: DEMO-01 (5.2), the seven control cases (Appendix A), the paraphrases
named in sections 9 and 12, and the labelling rule of 4.1 (an offer, not a mention). Teaching registry rows DEMO-C* and the
DEMO-D1 median of 400 000 ₸/m² come from data/registry_eval.csv and data/market_prices_eval.csv."""
from pathlib import Path

import pytest

from adal.extract import extract_rules
from adal.match import load_registry
from adal.pipeline import check
from adal.signals import read_prices

DATA = Path(__file__).resolve().parent.parent / "data"
REGISTRY = load_registry(DATA / "registry_eval.csv")
PRICES = read_prices(DATA / "market_prices_eval.csv")


def run(text: str, date: str = "2026-11-20", **card) -> dict:
    return check(text, published_at=date, registry=REGISTRY, prices=PRICES, **card)


def test_demo_01_matches_the_brief_example():
    result = run("ЖК Демо, корпус 1: бронь за 500 000 тенге", "2026-11-27")
    assert (result["complex_id"], result["match_status"], result["risk"]) == ("DEMO-C1", "matched", "red")
    assert sorted(result["flags"]) == ["early_booking", "no_permit"] and result["price_kind"] == "unknown"
    quotes = [e["quote"] for e in result["evidence"] if e["flag"] == "early_booking"]
    assert quotes and quotes[0] in "ЖК Демо, корпус 1: бронь за 500 000 тенге"


def test_a1_guarantee_and_ddu_is_green():
    result = run("ЖК Теңіз Самалы, гарантия КЖК. Заключаем ДДУ, оплата через банк второго уровня.")
    assert (result["risk"], result["flags"]) == ("green", [])


def test_a2_paid_booking_without_basis_is_red_with_two_grounds():
    result = run("ЖК Batys Park, 41 мкр. Внесите бронь 300 000 тг.")
    assert result["risk"] == "red"
    assert {e["type"] for e in result["evidence"]} >= {"text", "registry"}


def test_a3_tower_without_address_is_insufficient_but_keeps_the_flag():
    result = run("Вторая башня, внесите бронь.")
    assert (result["match_status"], result["risk"], result["complex_id"]) == ("insufficient_data", "insufficient_data", None)
    assert result["flags"] == ["early_booking"]


def test_a4_named_complex_not_in_registry_is_unknown_object():
    result = run("ЖК «Каспий Бриз», 35 мкр, участок 12. Квартиры от 45 м².")
    assert (result["match_status"], result["risk"], result["flags"]) == ("not_found", "insufficient_data", ["unknown_object"])


def test_a5_first_instalment_with_permit_is_green_and_deposit():
    result = run("ЖК Жасыл Бақ, корпус 2. Первый взнос 3 млн тенге, остальное по ДДУ.", price_kzt=3_000_000, district_id="DEMO-D1")
    assert (result["risk"], result["price_kind"], result["flags"]) == ("green", "deposit", [])


@pytest.mark.parametrize("price, risk", [(15_000_000, "green"), (14_900_000, "yellow")])
def test_a6_price_threshold_is_strict(price, risk):
    result = run("ЖК Жасыл Бақ: 2-комн., 50 м², ДДУ.", price_kzt=price, area_m2=50, district_id="DEMO-D1")
    assert result["risk"] == risk and ("price_anomaly" in result["flags"]) == (risk == "yellow")


def test_a7_completed_with_other_developer_is_yellow_else_not_applicable():
    mismatch = run("ЖК Ақ Желкен сдан. Застройщик ТОО «Жаңа Қала».")
    plain = run("ЖК Ақ Желкен сдан, ключи сразу.")
    assert (mismatch["risk"], sorted(mismatch["flags"])) == ("yellow", ["completed", "developer_mismatch"])
    assert (plain["risk"], plain["flags"]) == ("not_applicable", ["completed"])


def test_registry_version_on_the_listing_date_decides():
    assert run("ЖК Арай Резиденс: бронь 300 000 тг.", "2026-09-15")["risk"] == "red"
    assert run("ЖК Арай Резиденс: продажи по ДДУ.", "2026-10-20")["risk"] == "green"


@pytest.mark.parametrize("text, flag", [
    ("Закрепим за вами квартиру — внесите 1 млн.", "early_booking"),
    ("Пәтерді өзіңізге бекітіп қою үшін 500 мың теңге төлеңіз.", "early_booking"),
    ("Рассрочка без банка напрямую от застройщика.", "direct_installment"),
    ("Банксіз, тікелей құрылыс салушыдан 18 айға бөліп төлеу.", "direct_installment"),
    ("Заключаем договор о намерениях.", "preliminary_contract"),
    ("Алдын ала келісімшарт жасасамыз, қалғанын кейін төлейсіз.", "preliminary_contract"),
    ("Вступайте в ЖСК, паевой взнос от 5 млн.", "share_scheme"),
    ("bron 500 000 tg, kvartira zakreplyaetsya za vami.", "early_booking"),
])
def test_paraphrases_from_the_brief(text, flag):
    assert flag in extract_rules(text)


@pytest.mark.parametrize("text", [
    "Продажа по ДДУ, есть разрешение акимата.",
    "ТҮК кепілдігімен үлестік қатысу шарты (ҮҚШ) бойынша сатылым.",
    "Бронь бесплатная, деньги до договора не принимаем.",
    "Рассрочки нет, только ипотека через банк.",
    "Абай болыңыз! Рұқсатсыз үйлерге бронь үшін ақша төлемеңіз.",
    "Управление предупреждает: предварительные договоры незаконны.",
    "Ертерек алсаңыз, бағасын бекітіп алуға болады.",
])
def test_mentions_negations_and_legal_contracts_are_not_schemes(text):
    assert extract_rules(text) == {}
