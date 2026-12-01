"""No personal data is kept or sent to a model: phones, e-mails, IIN and card numbers are masked; company BINs and official
city numbers stay, because the buyer needs them."""
from adal.llm import LlmConfig, chat
from adal.match import load_registry
from adal.privacy import is_iin, mask
from adal.upload import parse_jsonl


def test_phones_emails_iin_and_cards_are_masked():
    text = "Звоните +7 701 123 45 67 или 8(777)1234567, пишите ivan.petrov@mail.kz, ИИН 900515300123, карта 4111 1111 1111 1111"
    masked = mask(text)
    assert "<phone>" in masked and "701" not in masked and "777" not in masked
    assert "<email>" in masked and "<iin>" in masked and "<card>" in masked


def test_company_bin_and_official_city_numbers_stay():
    text = "Застройщик ТОО «СК А-Строймонтаж», БИН 080140018654. Прокуратура: 42-34-10 (17)."
    assert mask(text) == text
    assert not is_iin("080140018654") and is_iin("900515300123")


def test_the_model_never_receives_a_phone_number():
    sent = {}

    def transport(url, headers, payload, timeout):
        sent.update(payload)
        return {"choices": [{"message": {"content": "ok"}}]}
    chat(LlmConfig(api_key="k"), [{"role": "user", "content": "ЖК Centrium, звоните +7 701 123 45 67"}], transport=transport)
    assert "701" not in sent["messages"][0]["content"] and "<phone>" in sent["messages"][0]["content"]


def test_an_uploaded_ad_is_stored_without_the_sellers_phone():
    items, _ = parse_jsonl('{"listing_id": "P1", "text": "ЖК Centrium рассрочка, звоните +7 701 123 45 67"}', load_registry(), now="2026-12-01T00:00:00+00:00")
    assert "701" not in items[0]["text"] and "<phone>" in items[0]["text"]
