from adal.extract import extract_rules
from adal.match import compact, load_registry, match_complex
from adal.pipeline import check

REGISTRY = load_registry()


def test_kazakh_and_latin_spellings_match_same_complex():
    assert match_complex("ЖК “АҚБОСАҒА” 8/8", REGISTRY).complex.complex_id == "AKT-AKBOSAGA"
    assert match_complex("32а ш.а ЖК Aqbosaga", REGISTRY).complex.complex_id == "AKT-AKBOSAGA"
    assert match_complex("NŌYA тұрғын үй кешені", REGISTRY).complex.complex_id == "AKT-NOYA"


def test_unknown_named_complex_is_not_found_but_plain_text_is_insufficient():
    assert match_complex("Продам ЖК Фантазия 2 комнаты", REGISTRY).status == "not_found"
    assert match_complex("Продам квартиру, срочно", REGISTRY).status == "insufficient_data"


def test_booking_in_unpermitted_complex_is_red_with_text_and_registry_evidence():
    text = "ЖК Terra Nova в Актау.\nБронирование уже открыто."
    result = check(text, published_at="2026-11-01", registry=REGISTRY)
    assert result["risk"] == "yellow" or result["risk"] == "red"
    assert result["complex_id"] == "AKT-TERRA-NOVA"
    assert "early_booking" in result["flags"] and "no_permit" in result["flags"]
    assert result["risk"] == "red"
    assert {e["type"] for e in result["evidence"]} >= {"text", "registry"}
    assert result["_evidence_problems"] == []


def test_listing_older_than_registry_record_is_insufficient_data():
    result = check("ЖК Мунара, бронирование открыто", published_at="2025-05-05", registry=REGISTRY)
    assert result["risk"] == "insufficient_data" and result["complex_id"] == "AKT-MUNARA" and result["match_status"] == "matched"
    assert "нет записи на дату" in result["advice_ru"]


def test_rules_return_exact_line_quotes():
    text = "Первая строка\nРассрочка от застройщика 12 месяцев\nтретья"
    quote = extract_rules(text)["direct_installment"]
    assert quote in text


def test_compact_folds_scripts_and_diacritics():
    assert compact("Aqtas Hills") == compact("Aktas Hills")
    assert compact("Мұнара") == compact("Мунара")
    assert compact("NŌYA") == "noya"


def test_monitor_parses_complex_page_and_ignores_disclaimer_as_scheme():
    from adal.monitor import parse_complex_page
    raw = ("<html><head><meta property=\"og:image\" content=\"https://x/y.jpg\"></head><body><h1>ЖК Тест</h1>"
           "<div>Застройщик</div><div>ТОО Пример</div><div>мкрн 14-й, 1</div><div>Дом 1</div><div>Строится</div>"
           "<div>Рассрочка</div><div>Доступно</div>"
           "<p>Информация о ЖК опубликована с целью изучения спроса. Договоры о долевом участии будут заключаться позже.</p></body></html>")
    record = parse_complex_page(raw, "https://korter.kz/x")
    assert record["building"] == 1 and record["installment"] and record["disclaimer"]
    assert record["developer"] == "ТОО Пример" and record["image"].endswith("y.jpg")
    assert "долев" not in record["text"].lower()


def test_channel_parser_keeps_only_relevant_posts():
    from adal.monitor import parse_channel
    raw = ('<div data-post="c/1"><div class="tgme_widget_message_text js">Погода завтра</div><time datetime="2026-11-28T10:00:00+00:00"></time></div>'
           '<div data-post="c/2"><div class="tgme_widget_message_text js">Выявлена реклама ЖК без разрешения для дольщиков</div><time datetime="2026-11-27T09:00:00+00:00"></time></div>')
    posts = parse_channel(raw)
    assert [p["id"] for p in posts] == ["c/2"] and posts[0]["published_at"] == "2026-11-27"


def test_named_complex_without_zhk_word_is_not_found_but_unnamed_text_is_insufficient():
    assert match_complex("Townville Residence: заходите на просмотр", REGISTRY).status == "not_found"
    assert match_complex("АКЦИЯ от 260 000 ₸/м² квартиры в Актау", REGISTRY).status == "insufficient_data"
