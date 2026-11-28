"""Risk ladder from the track brief (section 4). Pure, deterministic, no I/O."""
from dataclasses import dataclass

PAYMENT_SCHEMES = frozenset(
    {"preliminary_contract", "early_booking", "direct_installment", "share_scheme"}
)


@dataclass(frozen=True)
class Assessment:
    flags: tuple[str, ...]
    risk: str
    construction_scope: str


def _scope(match_status: str, construction_status: str) -> str:
    if match_status != "matched":
        return "unknown"
    if construction_status == "completed":
        return "completed"
    if construction_status in ("building", "problem"):
        return "pre_completion"
    return "unknown"


def _finish(flags: set[str], risk: str, scope: str) -> Assessment:
    return Assessment(flags=tuple(sorted(flags)), risk=risk, construction_scope=scope)


def assess(
    *,
    match_status: str,
    construction_status: str,
    basis_status: str,
    text_flags: frozenset[str],
    developer_mismatch: bool,
    price_anomaly: bool,
) -> Assessment:
    matched = match_status == "matched"
    scope = _scope(match_status, construction_status)
    flags = set(text_flags)
    if price_anomaly:
        flags.add("price_anomaly")
    if match_status == "not_found":
        flags.add("unknown_object")
    if matched and developer_mismatch:
        flags.add("developer_mismatch")

    if not matched:
        risk = "yellow" if price_anomaly else "insufficient_data"
        return _finish(flags, risk, scope)

    independent_yellow = developer_mismatch or price_anomaly

    if scope == "completed":
        flags.add("completed")
        flags.difference_update(PAYMENT_SCHEMES)
        return _finish(flags, "yellow" if independent_yellow else "not_applicable", scope)

    no_permit = scope == "pre_completion" and basis_status == "confirmed_absent"
    if no_permit:
        flags.add("no_permit")
    has_scheme = bool(flags & PAYMENT_SCHEMES)
    building = construction_status == "building"

    if building and no_permit and has_scheme:
        return _finish(flags, "red", scope)
    if independent_yellow or no_permit or construction_status == "problem" or (building and has_scheme):
        return _finish(flags, "yellow", scope)
    if scope == "unknown" or basis_status not in ("permit", "guarantee"):
        return _finish(flags, "insufficient_data", scope)
    return _finish(flags, "green", scope)
