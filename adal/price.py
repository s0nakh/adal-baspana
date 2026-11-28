"""price_anomaly: full price per m2 strictly below 75% of the district median."""

THRESHOLD_NUM = 3
THRESHOLD_DEN = 4


def is_price_anomaly(full_price_kzt: int | None, area_m2: float | None, median_kzt_m2: int | None) -> bool:
    if not full_price_kzt or not area_m2 or not median_kzt_m2:
        return False
    if full_price_kzt <= 0 or area_m2 <= 0 or median_kzt_m2 <= 0:
        return False
    # price/area < 3/4 * median, cross-multiplied to avoid float rounding at the boundary
    return full_price_kzt * THRESHOLD_DEN < THRESHOLD_NUM * median_kzt_m2 * area_m2
