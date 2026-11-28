from adal.ad_law import applies, check_ad
from adal.match import load_registry

REGISTRY = load_registry()
AD_FULL = "ЖК Пример. Застройщик: ТОО «Алем Строй». Разрешение акимата № 123 от 12.03.2026. Уполномоченная компания: АО «Банк». Квартиры от 400 000 тг/м2."
AD_BARE = "Продаётся квартира в новостройке, рассрочка без процентов, бронь 500 000 тг. Звоните прямо сейчас, количество квартир ограничено!"


def states(text):
    return {row["id"]: row["state"] for row in check_ad(text, REGISTRY)}


def test_full_ad_has_every_article_23_item():
    assert states(AD_FULL) == {"permit": "found", "developer": "found", "authorized": "found"}


def test_quotes_are_exact_substrings():
    for row in check_ad(AD_FULL, REGISTRY):
        assert row["quote"] in AD_FULL


def test_bare_ad_lacks_every_item():
    assert set(states(AD_BARE).values()) == {"missing"}


def test_permit_number_without_date_is_partial():
    assert states("Квартиры в ЖК Пример по разрешению № 77, звоните по телефону в любое время суток!")["permit"] == "partial"


def test_short_text_is_not_an_advertisement():
    assert check_ad("Terra Nova", REGISTRY) is None


def test_only_developer_publications_are_checked():
    assert applies("social", AD_BARE) and not applies("catalog", AD_BARE) and not applies("social", "Погода в Актау")
