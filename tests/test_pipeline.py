"""Checks on the analysis outputs. Run after `python3 run_all.py`:

    python3 -m pytest -q
"""

import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT, CLEAN = os.path.join(ROOT, "outputs"), os.path.join(ROOT, "data", "clean")
sys.path.insert(0, os.path.join(ROOT, "src"))


def out(name):
    return pd.read_csv(os.path.join(OUT, f"{name}.csv"))


# ---------------------------------------------------------------- data integrity
def test_crash_count():
    c = pd.read_csv(os.path.join(CLEAN, "crashes_clean.csv"))
    assert len(c) == 9774, "corridor main-lane crash count changed"
    assert c["crash_id"].is_unique


def test_unit_flags_cover_every_crash():
    f = pd.read_csv(os.path.join(CLEAN, "units_crash_flags.csv"))
    assert f["crashes"].sum() == 9774


def test_truck_miles_total():
    e = pd.read_csv(os.path.join(CLEAN, "exposure_county_year.csv"))
    assert e["truck_miles"].sum() / 1e9 == pytest.approx(12.16, rel=0.01)
    assert set(e["year"]) == set(range(2016, 2026))
    assert (e["truck_miles"] > 0).all()


# ---------------------------------------------------------------- benchmark
def test_headline_rates():
    s = out("benchmark_severity").set_index("group")
    assert s.loc["any crash", "rate_per_M"] == pytest.approx(0.804, abs=0.005)
    assert s.loc["fatal", "rate_per_M"] * 100 == pytest.approx(1.23, abs=0.02)
    assert s.loc["any crash", "ci_low"] < s.loc["any crash", "rate_per_M"] < s.loc["any crash", "ci_high"]


def test_matched_benchmark_is_lower_than_naive():
    b = out("bias_finding")
    assert (b["B_matched_daylight_rural"] < b["A_naive_all_conditions"]).all()
    assert b["naive_overstates_human_risk_by_pct"].between(50, 150).all()
    assert (b["B_matched_and_unimpaired"] <= b["B_matched_daylight_rural"]).all()


def test_measured_exposure_validates_qie():
    m = out("measured_exposure")
    day_measured = m.loc[m["method"].str.contains("PennDOT"), "share"].iloc[0]
    day_qie = m.loc[(m["measure"] == "daylight share of truck-miles") & m["method"].str.contains("QIE"), "share"].iloc[0]
    wet_measured = m.loc[m["method"].str.contains("this hour or"), "share"].iloc[0]
    wet_qie = m.loc[(m["measure"] == "wet-road share of truck-miles") & m["method"].str.contains("QIE"), "share"].iloc[0]
    assert abs(day_measured - day_qie) < 0.06
    assert abs(wet_measured - wet_qie) < 0.04


def test_headline_holds_with_measured_exposure():
    chk = out("measured_bias_check")
    assert (chk["matched_with_measured_daylight"] < chk["naive"]).all()


# ---------------------------------------------------------------- proof math
def test_miles_to_prove_math():
    from day4_proof import miles_to_prove, zero_event_miles
    rate = 1e-6
    assert zero_event_miles(rate) == pytest.approx(3.0e6, rel=0.01)  # rule of three
    m10, m20, m50 = (miles_to_prove(rate, r) for r in (0.1, 0.2, 0.5))
    assert m10 > m20 > m50 > zero_event_miles(rate)
    assert miles_to_prove(rate, 0.0) == np.inf


def test_solar_elevation_known_values():
    from measured_exposure import solar_elevation
    # Huntsville, TX (30.7 N, 95.6 W): solar noon near the June solstice is ~83 degrees up; midnight is below
    t = pd.DatetimeIndex(["2024-06-21 18:30", "2024-06-21 06:00"], tz="UTC")
    el = solar_elevation(30.7, -95.6, t)
    assert el[0] == pytest.approx(82.7, abs=1.5)
    assert el[1] < -20


# ---------------------------------------------------------------- models
def test_empirical_bayes_shrinks_toward_spf():
    s = out("eb_sites")
    for y in ["crashes", "ka"]:
        w = s[f"{y}_weight_on_spf"]
        assert w.between(0, 1).all()
        lo = np.minimum(s[y], s[f"{y}_spf"]) - 1e-9
        hi = np.maximum(s[y], s[f"{y}_spf"]) + 1e-9
        assert s[f"{y}_eb"].between(lo, hi).all()


def test_severity_model_beats_base_rate():
    m = out("severity_metrics").set_index("model")
    assert m.loc["logistic regression", "roc_auc"] > 0.70
    assert m.loc["logistic regression", "average_precision"] > 2 * m.loc["base rate only", "average_precision"]
    assert m.loc["logistic regression", "brier"] <= m.loc["base rate only", "brier"]


# ---------------------------------------------------------------- second corridor
@pytest.mark.skipif(not os.path.exists(os.path.join(OUT, "i10", "bias_finding.csv")),
                    reason="run CORRIDOR=i10 python3 run_all.py first")
def test_findings_hold_on_i10():
    b = pd.read_csv(os.path.join(OUT, "i10", "bias_finding.csv")).set_index("metric")
    for key in ["any crash (per M truck-miles)", "serious or fatal (per 100M)"]:
        assert b.loc[key, "B_ci_high"] < b.loc[key, "A_naive_all_conditions"]
    m = pd.read_csv(os.path.join(OUT, "i10", "measured_exposure.csv"))
    day = m[m["measure"].str.startswith("daylight")].set_index("method")["share"]
    assert abs(day.filter(like="PennDOT").iloc[0] - day.filter(like="QIE").iloc[0]) < 0.06


# ---------------------------------------------------------------- target checker and scenarios
def test_target_check_matches_rule_of_three():
    from scipy import stats
    from target_check import check
    rate = 1.7e-8
    edge = stats.chi2.ppf(0.95, 2) / 2 / rate          # ~3 / rate
    assert check(edge * 1.01, 0, rate).verdict.startswith("meets")
    assert not check(edge * 0.99, 0, rate).verdict.startswith("meets")
    r = check(edge * 0.5, 0, rate)
    assert abs(r.miles + r.more_miles_if_no_events - edge) / edge < 1e-9
    assert check(1e7, 3, rate).verdict.startswith("worse")


def test_scenarios_cover_all_serious_crashes():
    s = pd.read_csv(os.path.join(OUT, "scenario_priorities.csv"))
    c = pd.read_csv(os.path.join(CLEAN, "crashes_clean.csv"))
    known = c[(c["light"] != "unknown") & (c["surface"] != "unknown")]
    assert s["serious"].sum() == known["serious_or_fatal"].sum()
    assert abs(s["share_of_all_serious"].sum() - 1) < 1e-9
    assert s.iloc[0]["collision"] == "rear end" and s.iloc[0]["light"] == "dark/twilight"


def test_sql_matches_pandas():
    import run_sql
    checks = run_sql.check(run_sql.run_all(run_sql.connect()))
    assert all(ok for _, ok in checks), [c for c, ok in checks if not ok]


def test_safety_case_uses_current_numbers():
    import safety_case
    e = safety_case.evidence()
    d = safety_case.dot(e)
    assert f"{e['bar']:.2f}" in d and "to be developed" in d
    assert d.count("->") == 19
