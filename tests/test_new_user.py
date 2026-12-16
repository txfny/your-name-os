"""A brand-new user, day one through week two. If these fail, a stranger who
forks this repo gets a coach that's wrong about them before they've logged anything."""
import json
import os
from datetime import date, timedelta

import pytest

from shared.readiness import compute_hrv_baseline, compute_readiness, compute_rhr_baseline
from shared.ivg import run_ivg

TODAY = date(2026, 1, 15)  # a Thursday


def log(dirpath, d, hrv=None, rhr=None):
    os.makedirs(dirpath, exist_ok=True)
    snap = {}
    if hrv is not None:
        snap["hrv_ms"] = hrv
    if rhr is not None:
        snap["rhr_bpm"] = rhr
    with open(os.path.join(dirpath, f"{d.isoformat()}-session.json"), "w") as f:
        json.dump({"date": d.isoformat(), "snapshot": snap}, f)


def good_day(**over):
    snap = {"hrv_ms": 30, "rhr_bpm": 70, "sleep_hours": 8, "energy": 7, "symptom_load": 0}
    snap.update(over)
    return snap


# --- readiness: never judge a stranger by someone else's normal -----------------

@pytest.mark.parametrize("hrv", [15, 30, 45, 120])
def test_day_one_hrv_never_drives_the_tier(tmp_path, hrv):
    base = compute_hrv_baseline(str(tmp_path / "sessions"), TODAY)
    assert base["source"] == "learning"
    r = compute_readiness(good_day(hrv_ms=hrv), hrv_baseline=base)
    assert r["tier"] == "HIGH", r["reasoning"]
    assert r["signals"]["hrv"]["learning"] is True


@pytest.mark.parametrize("rhr", [45, 60, 80])
def test_day_one_rhr_never_drives_the_tier(rhr):
    r = compute_readiness(good_day(rhr_bpm=rhr))
    assert r["tier"] == "HIGH", r["reasoning"]
    assert r["signals"]["rhr"]["learning"] is True


def test_hrv_baseline_is_learned_from_your_own_mornings(tmp_path):
    sd = str(tmp_path / "sessions")
    for i in range(1, 8):
        log(sd, TODAY - timedelta(days=i), hrv=30)
    base = compute_hrv_baseline(sd, TODAY)
    assert base["source"] == "rolling" and base["mean"] == 30
    assert compute_readiness(good_day(hrv_ms=30), hrv_baseline=base)["signals"]["hrv"]["tier"] == "HIGH"
    assert compute_readiness(good_day(hrv_ms=20), hrv_baseline=base)["signals"]["hrv"]["tier"] == "LOW"


def test_six_mornings_is_still_learning(tmp_path):
    sd = str(tmp_path / "sessions")
    for i in range(1, 7):
        log(sd, TODAY - timedelta(days=i), hrv=30)
    assert compute_hrv_baseline(sd, TODAY)["source"] == "learning"


def test_rhr_average_comes_from_your_logs(tmp_path):
    sd = str(tmp_path / "sessions")
    assert compute_rhr_baseline(sd, TODAY) is None
    for i, v in enumerate([68, 70, 72], start=1):
        log(sd, TODAY - timedelta(days=i), rhr=v)
    assert compute_rhr_baseline(sd, TODAY) == 70
    r = compute_readiness(good_day(rhr_bpm=80, rhr_7day_avg=70))
    assert r["signals"]["rhr"]["tier"] == "LOW"


def test_no_borrowed_baseline_numbers_left_in_code():
    src = open(os.path.join(os.path.dirname(__file__), "..", "azure-functions", "shared", "readiness.py")).read()
    assert "COLD_START_MEAN" not in src and "RHR_BASELINE_MEAN" not in src


# --- gap check: day one isn't "missing data" ----------------------------------

def test_fresh_install_has_no_gaps(tmp_path):
    r = run_ivg(TODAY, str(tmp_path / "sessions"))
    assert r["status"] == "clear", r


def test_days_before_your_first_log_are_not_gaps(tmp_path):
    sd = str(tmp_path / "sessions")
    log(sd, TODAY - timedelta(days=1))  # started Wednesday
    assert run_ivg(TODAY, sd)["status"] == "clear"


def test_a_missed_day_after_you_started_is_still_a_gap(tmp_path):
    sd = str(tmp_path / "sessions")
    log(sd, TODAY - timedelta(days=3))  # Monday
    log(sd, TODAY - timedelta(days=1))  # Wednesday, Tuesday missing
    r = run_ivg(TODAY, sd)
    assert r["status"] == "gaps_found"
    assert [g["day"] for g in r["gaps"]] == ["Tuesday"]


def test_typed_units_are_read_as_numbers(tmp_path):
    sd = str(tmp_path / "sessions")
    for i in range(1, 8):
        log(sd, TODAY - timedelta(days=i), hrv=30, rhr=66)
    base = compute_hrv_baseline(sd, TODAY)
    r = compute_readiness({"hrv_ms": "29ms", "rhr_bpm": "66 bpm", "rhr_7day_avg": 66,
                           "sleep_hours": "7.5 hrs", "symptom_load": 0}, hrv_baseline=base)
    assert r["signals"]["hrv"]["value"] == 29 and r["signals"]["sleep"]["value"] == 7.5
    assert r["tier"] == "HIGH", r["reasoning"]


def test_nonsense_text_is_ignored_not_crashed():
    r = compute_readiness({"hrv_ms": "idk", "sleep_hours": 8, "symptom_load": 0})
    assert "hrv" not in r["signals"] and r["tier"] == "HIGH"
