"""Control cases from the track brief, Appendix A, plus ladder edge cases."""
from adal.risk import assess


def run(match="matched", construction="building", basis="permit", flags=(), mismatch=False, anomaly=False):
    return assess(
        match_status=match,
        construction_status=construction,
        basis_status=basis,
        text_flags=frozenset(flags),
        developer_mismatch=mismatch,
        price_anomaly=anomaly,
    )


def test_case1_guarantee_counts_like_permit_green():
    result = run(basis="guarantee")
    assert result.risk == "green"
    assert result.flags == ()


def test_case2_confirmed_absent_with_paid_booking_is_red():
    result = run(basis="confirmed_absent", flags={"early_booking"})
    assert result.risk == "red"
    assert result.flags == ("early_booking", "no_permit")
    assert result.construction_scope == "pre_completion"


def test_case3_unidentified_listing_keeps_text_flag_and_is_insufficient():
    result = run(match="insufficient_data", construction="unknown", basis="unknown", flags={"early_booking"})
    assert result.risk == "insufficient_data"
    assert result.flags == ("early_booking",)
    assert result.construction_scope == "unknown"


def test_case4_not_found_sets_unknown_object_and_is_insufficient():
    result = run(match="not_found", construction="unknown", basis="unknown")
    assert result.risk == "insufficient_data"
    assert result.flags == ("unknown_object",)


def test_case5_deposit_price_is_not_anomaly_so_green():
    assert run().risk == "green"


def test_case7_completed_with_developer_mismatch_is_yellow():
    result = run(construction="completed", mismatch=True)
    assert result.risk == "yellow"
    assert result.flags == ("completed", "developer_mismatch")
    assert result.construction_scope == "completed"


def test_case7_completed_without_independent_flags_is_not_applicable():
    result = run(construction="completed")
    assert result.risk == "not_applicable"
    assert result.flags == ("completed",)


def test_completed_ignores_payment_schemes():
    assert run(construction="completed", flags={"early_booking"}).risk == "not_applicable"


def test_building_with_scheme_but_permit_is_yellow():
    assert run(flags={"direct_installment"}).risk == "yellow"


def test_building_unknown_basis_without_flags_is_insufficient():
    assert run(basis="unknown").risk == "insufficient_data"


def test_building_unknown_basis_with_scheme_is_yellow():
    assert run(basis="unknown", flags={"share_scheme"}).risk == "yellow"


def test_confirmed_absent_without_scheme_is_yellow():
    result = run(basis="confirmed_absent")
    assert result.risk == "yellow"
    assert result.flags == ("no_permit",)


def test_problem_object_is_yellow_and_pre_completion():
    result = run(construction="problem")
    assert result.risk == "yellow"
    assert result.construction_scope == "pre_completion"


def test_unmatched_with_price_anomaly_is_independent_yellow():
    result = run(match="insufficient_data", construction="unknown", basis="unknown", anomaly=True)
    assert result.risk == "yellow"


def test_unmatched_ignores_developer_mismatch():
    result = run(match="not_found", construction="unknown", basis="unknown", mismatch=True)
    assert "developer_mismatch" not in result.flags
