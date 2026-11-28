from adal.evidence import validate_evidence
from adal.price import is_price_anomaly


def test_exactly_75_percent_of_median_is_not_anomaly():
    assert is_price_anomaly(15_000_000, 50, 400_000) is False


def test_just_below_threshold_is_anomaly():
    assert is_price_anomaly(14_900_000, 50, 400_000) is True


def test_missing_inputs_skip_calculation():
    assert is_price_anomaly(None, 50, 400_000) is False
    assert is_price_anomaly(15_000_000, 0, 400_000) is False
    assert is_price_anomaly(15_000_000, 50, None) is False


def test_exact_substring_quote_is_valid():
    text = "ЖК Демо, корпус 1: бронь за 500 000 тенге"
    evidence = [{"flag": "early_booking", "type": "text", "quote": "бронь за 500 000 тенге"}]
    assert validate_evidence(text, evidence) == []


def test_paraphrased_quote_is_rejected():
    text = "ЖК Демо, корпус 1: бронь за 500 000 тенге"
    evidence = [{"flag": "early_booking", "type": "text", "quote": "бронь за 500000 тенге"}]
    assert len(validate_evidence(text, evidence)) == 1


def test_empty_quote_is_rejected():
    evidence = [{"flag": "early_booking", "type": "text", "quote": ""}]
    assert len(validate_evidence("любой текст", evidence)) == 1


def test_registry_evidence_requires_source_ref():
    evidence = [{"flag": "no_permit", "type": "registry", "complex_id": "C1", "field": "basis_status", "value": "confirmed_absent"}]
    assert len(validate_evidence("текст", evidence)) == 1
