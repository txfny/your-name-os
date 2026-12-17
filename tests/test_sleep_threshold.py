"""7 hours of sleep is enough. The rule cites Watson 2015 (adults need 7+ hours),
so a 7-hour night must not, on its own, cut someone's workout to MODERATE."""
import pytest

from shared.readiness import compute_readiness


def day(sleep):
    return {"hrv_ms": 52, "rhr_bpm": 58, "sleep_hours": sleep, "energy": 7, "symptom_load": 0}


def test_seven_hours_is_full_programming():
    r = compute_readiness(day(7))
    assert r["signals"]["sleep"]["tier"] == "HIGH"
    assert r["tier"] == "HIGH"


@pytest.mark.parametrize("sleep,tier", [(4.9, "LOW"), (5, "MODERATE"), (6.9, "MODERATE"),
                                        (7, "HIGH"), (7.5, "HIGH"), ("7 hrs", "HIGH")])
def test_sleep_boundaries(sleep, tier):
    assert compute_readiness(day(sleep))["signals"]["sleep"]["tier"] == tier
