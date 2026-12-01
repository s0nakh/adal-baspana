"""The conversational assistant: routing, the code check of model answers, and the keyless fallback (no network in tests)."""
from adal.assistant import check_answer, converse
from adal.chat import conversational
from adal.llm import LlmConfig
from adal.match import load_registry
from adal.qa import Passage

REGISTRY = load_registry()
SOURCES = [Passage("Бронь и задаток", "Договор бронирования не даёт прав и гарантий закона.", "https://www.gov.kz/x"),
           Passage("Куда сообщить", "Прокуратура: 42-34-10 (17).", "https://www.gov.kz/y")]


def test_question_about_a_deal_is_conversation_not_an_ad():
    assert conversational("привет, поможешь мне разобраться с одним ЖК? мне предлагают отличную цену но документов у них нет")


def test_pasted_advertisement_is_not_conversation():
    ad = "ЖК Terra Nova!\n2-комнатные квартиры\nЦена 300 000 тг/м²\nЗвоните <phone>\n#актау #новостройка"
    assert not conversational(ad)


def test_answer_with_an_invented_number_is_rejected():
    assert check_answer("Договор бронирования не даёт прав [1]. Звоните 77-77-77 [2].", SOURCES, "куда звонить") is None


def test_answer_backed_by_sources_is_accepted_with_its_references():
    text, refs = check_answer("Договор бронирования не даёт прав и гарантий закона [1]. Прокуратура: 42-34-10 (17) [2].", SOURCES, "бронь")
    assert refs == [1, 2] and "[" not in text


def test_reference_to_a_missing_source_is_rejected():
    assert check_answer("Это так [5].", SOURCES, "?") is None


def test_without_a_model_the_sources_are_shown():
    result = converse("Какие договоры нельзя подписывать?", "ru", REGISTRY, config=LlmConfig(api_key=None))
    assert result["engine"] == "sources" and any(b["type"] == "sources" for b in result["blocks"])


def test_greeting_with_a_question_is_not_the_help_template():
    from adal.chat import respond
    from adal.monitor import load_feed
    answer = respond("привет, мне предлагают отличную цену, но документов нет, что делать?", lang="ru", specialist=False,
                     registry=REGISTRY, feed=load_feed(), qa_llm=LlmConfig(api_key=None), strict_lang=True)
    assert answer["intent"] == "converse"


def test_invented_web_address_is_removed():
    text, _ = check_answer("Проверьте на портале (https://kzk.kz) [1].", SOURCES, "где проверить")
    assert "kzk.kz" not in text


def test_spoken_thousands_in_the_question_count_as_known():
    assert check_answer("Цена 200 000 ₸ за м² ниже средней [1].", SOURCES, "цена 200 тыщ за квадрат") is not None


def test_resident_question_with_specialist_words_is_answered():
    from adal.chat import respond
    from adal.monitor import load_feed
    for question in ("сколько стоит квартира в актау?", "что проверить у застройщика первым делом?"):
        answer = respond(question, lang="ru", specialist=False, registry=REGISTRY, feed=load_feed(), qa_llm=LlmConfig(api_key=None), strict_lang=True)
        assert answer["intent"] == "converse", question


def test_misspelt_complex_name_shows_its_registry_status():
    from adal.chat import respond
    from adal.monitor import load_feed
    answer = respond("привет можно купить квартиру в жк сэнтриум?", lang="ru", specialist=False, registry=REGISTRY, feed=load_feed(),
                     qa_llm=LlmConfig(api_key=None), strict_lang=True)
    assert answer["intent"] == "lookup" and answer["blocks"][0]["title"] == "Centrium"
def test_long_question_about_a_named_complex_starts_with_its_registry_card():
    from adal.chat import respond
    from adal.monitor import load_feed
    question = "Я увидела в инстаграм объявление от застройщика на продажу 2-х комн. квр по адресу 5 мкр ЖК Taras. У них есть разрешение?"
    answer = respond(question, lang="ru", specialist=False, registry=REGISTRY, feed=load_feed(), qa_llm=LlmConfig(api_key=None), strict_lang=True)
    card = answer["blocks"][0]
    assert card["type"] == "verdict" and card["title"] == "Taras" and card["note"]   # disputed sources are shown, not hidden


def test_reference_with_an_article_keeps_the_article_and_the_list_lines():
    passages = SOURCES + [Passage("Статья 18", "Разрешение акимата выдаётся по статье 18.", "https://adilet.zan.kz/x")]
    text, refs = check_answer("1. Нужно разрешение [3, ст. 18]. Проверьте на портале https://kzk.kz\n2. Не платите задаток [1].", passages, "можно купить?")
    assert "(ст. 18)" in text and "\n2." in text and refs == [1, 3]


def test_misspelt_complex_after_zhk_is_found_but_a_city_is_not():
    from adal.chat import fuzzy_complex
    assert fuzzy_complex("мне предлагают квартиру в жк тараз пятый микрорайон", REGISTRY).names[0] == "Taras"
    assert fuzzy_complex("я живу в Таразе, как проверить ЖК?", REGISTRY) is None
