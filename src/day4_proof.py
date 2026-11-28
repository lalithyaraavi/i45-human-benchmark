"""Day 4: how many driverless miles it takes to show an AV truck beats the human benchmark.

    python3 src/day4_proof.py

Uses the day 2-3 outputs. Writes
  outputs/miles_to_prove.csv      miles needed for each benchmark / outcome / improvement
  outputs/confidence_curves.csv   probability the AV is safer than a benchmark, as miles accumulate
  outputs/where_to_prove.csv      benchmark and miles needed by area x light
  outputs/sensitivity.csv         how the matched benchmark moves when each assumption changes
  outputs/public_miles_check.csv  what an illustrative ~48k miles with zero events does and doesn't show

Methods
  Miles to prove: one-sided exact Poisson test at alpha = 0.05 with 80% power. With M miles and benchmark
  rate L, the AV "passes" if its event count is at or below the largest k where P(X <= k | L*M) <= 0.05.
  Power is the chance of passing when the AV's true rate is (1 - r) * L. Miles to prove = the smallest M
  with power >= 80%. Benchmark treated as known (its own uncertainty is in the sensitivity table).
  Confidence curve: Bayesian. AV rate ~ Gamma(0.5 + k, M) (Jeffreys prior), with k set to the expected
  number of AV events after M miles. Curve = P(AV rate < benchmark).
"""

import os

import numpy as np
import pandas as pd
from scipy.stats import gamma, poisson

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN, OUT = os.path.join(ROOT, "data", "clean"), os.path.join(ROOT, "outputs")
ALPHA, POWER = 0.05, 0.80
ILLUSTRATIVE_MILES = 48_000  # ~200 trips x ~240 mi, from Waabi's public "nearly 200 trips" figure


def miles_to_prove(rate_per_mile, improvement, alpha=ALPHA, power=POWER):
    if improvement <= 0:
        return np.inf
    grid = np.geomspace(1e3, 1e13, 4000)
    for m in grid:
        mu0 = rate_per_mile * m
        k = poisson.ppf(alpha, mu0)
        if poisson.cdf(k, mu0) > alpha:
            k -= 1
        if k < 0:
            continue
        if poisson.cdf(k, (1 - improvement) * mu0) >= power:
            return m
    return np.inf


def zero_event_miles(rate_per_mile, alpha=ALPHA):
    """Miles with zero events needed before 'no better than humans' can be rejected (rule of three)."""
    return -np.log(alpha) / rate_per_mile


def prob_safer(av_true_rate, bench_rate, miles):
    k = av_true_rate * miles
    return gamma.cdf(bench_rate, a=0.5 + k, scale=1.0 / miles)


def benchmarks():
    sev = pd.read_csv(os.path.join(OUT, "benchmark_severity.csv")).set_index("group")
    b = pd.read_csv(os.path.join(OUT, "bias_finding.csv")).set_index("metric")
    a, s = "any crash (per M truck-miles)", "serious or fatal (per 100M)"
    return {
        ("naive: all corridor driving", "any crash"): sev.loc["any crash", "rate_per_M"] / 1e6,
        ("naive: all corridor driving", "serious or fatal"): b.loc[s, "A_naive_all_conditions"] / 1e8,
        ("matched: daylight, rural", "any crash"): b.loc[a, "B_matched_daylight_rural"] / 1e6,
        ("matched: daylight, rural", "serious or fatal"): b.loc[s, "B_matched_daylight_rural"] / 1e8,
        ("matched + unimpaired", "any crash"): b.loc[a, "B_matched_and_unimpaired"] / 1e6,
        ("matched + unimpaired", "serious or fatal"): b.loc[s, "B_matched_and_unimpaired"] / 1e8,
    }


def where_to_prove():
    """Area from measured road segments; daylight vs dark split within each area from quasi-induced exposure."""
    seg = pd.read_csv(os.path.join(OUT, "segments.csv"))
    seg["area2"] = np.where(seg["area"] == "rural", "rural", "urban")
    cr = pd.read_csv(os.path.join(OUT, "condition_rates.csv"))
    rows = []
    for area in ["rural", "urban"]:
        s = seg[seg["area2"] == area]
        c = cr[cr["area"] == area]
        for y, unit, col in [("crashes", 1e6, "crashes"), ("ka", 1e8, "ka")]:
            area_rate = s[col].sum() / (s["truck_miles_m"].sum() * 1e6)
            all_r = c[y].sum() / c["exposure_share"].sum()
            for light in ["daylight", "dark/twilight"]:
                cc = c[c["light2"] == light]
                mult = (cc[y].sum() / cc["exposure_share"].sum()) / all_r
                rate = area_rate * mult
                rows.append({"area": area, "light": light,
                             "outcome": "any crash" if y == "crashes" else "serious or fatal",
                             "human_rate": rate * unit, "rate_unit": "per M" if y == "crashes" else "per 100M",
                             "miles_to_prove_20pct": miles_to_prove(rate, 0.20),
                             "miles_to_prove_50pct": miles_to_prove(rate, 0.50),
                             "share_of_truck_miles": s["truck_miles_m"].sum() / seg["truck_miles_m"].sum()
                             * cc["exposure_share"].sum() / c["exposure_share"].sum()})
    return pd.DataFrame(rows)


def sensitivity(bench):
    """Matched benchmark under alternative assumptions (low / high)."""
    b = pd.read_csv(os.path.join(OUT, "bias_finding.csv")).set_index("metric")
    sev = pd.read_csv(os.path.join(OUT, "benchmark_severity.csv")).set_index("group")
    exp = pd.read_csv(os.path.join(CLEAN, "exposure_county_year.csv"))
    flags = pd.read_csv(os.path.join(CLEAN, "units_crash_flags.csv"))
    imputed_share = (exp["truck_miles"] * exp["share_of_miles_imputed"]).sum() / exp["truck_miles"].sum()
    ka_bus = flags.loc[(flags.bus_only == "busOnly") & (flags.ka == "KA"), "crashes"].sum() / \
        flags.loc[flags.ka == "KA", "crashes"].sum()
    any_bus = flags.loc[flags.bus_only == "busOnly", "crashes"].sum() / flags["crashes"].sum()
    underrep = sev.loc["any crash", "rate_corrected_per_M"] / sev.loc["any crash", "rate_per_M"]
    rows = []
    for outcome, key, unit, ci_lo, ci_hi, bus in [
        ("any crash", "any crash (per M truck-miles)", 1e6, "B_ci_low", "B_ci_high", any_bus),
        ("serious or fatal", "serious or fatal (per 100M)", 1e8, "B_ci_low", "B_ci_high", ka_bus),
    ]:
        base = b.loc[key, "B_matched_daylight_rural"]
        tests = [
            ("truck share of traffic +/-20%", base / 1.2, base / 0.8),
            ("2016-2020 imputed traffic counts +/-10%", base / (1 + 0.1 * imputed_share), base / (1 - 0.1 * imputed_share)),
            ("statistical uncertainty (crash counts + daylight split), 95%", b.loc[key, ci_lo], b.loc[key, ci_hi]),
            ("remove impaired truck drivers (Waabi's bar)", b.loc[key, "B_matched_and_unimpaired"], base),
            ("exclude bus-only crashes", base * (1 - bus), base),
        ]
        if outcome == "any crash":
            tests.append(("correct for unreported crashes (national factors)", base, base * underrep))
        for name, lo, hi in tests:
            rows.append({"outcome": outcome, "assumption": name, "base": base, "low": lo, "high": hi,
                         "rate_unit": "per M" if outcome == "any crash" else "per 100M",
                         "miles_to_prove_20pct_low": miles_to_prove(hi / unit, 0.2),
                         "miles_to_prove_20pct_high": miles_to_prove(lo / unit, 0.2)})
    return pd.DataFrame(rows)


def main():
    bench = benchmarks()

    rows = []
    for (b, outcome), rate in bench.items():
        for r in [0.1, 0.2, 0.3, 0.5]:
            rows.append({"benchmark": b, "outcome": outcome, "rate_per_mile": rate,
                         "improvement": r, "miles_to_prove": miles_to_prove(rate, r),
                         "zero_event_miles": zero_event_miles(rate)})
    mtp = pd.DataFrame(rows)
    mtp.to_csv(os.path.join(OUT, "miles_to_prove.csv"), index=False)

    # confidence curves: the AV is truly as safe as matched humans (r = 0) or 20% safer than them,
    # judged against the naive and the matched benchmark
    miles = np.geomspace(1e4, 1e10, 241)
    curves = []
    for outcome in ["any crash", "serious or fatal"]:
        matched = bench[("matched: daylight, rural", outcome)]
        for av_label, av_rate in [("AV as safe as matched humans", matched),
                                  ("AV 20% safer than matched humans", 0.8 * matched)]:
            for b in ["naive: all corridor driving", "matched: daylight, rural"]:
                p = prob_safer(av_rate, bench[(b, outcome)], miles)
                curves += [{"outcome": outcome, "av_truth": av_label, "judged_against": b, "miles": m,
                            "prob_av_safer": v} for m, v in zip(miles, p)]
    pd.DataFrame(curves).to_csv(os.path.join(OUT, "confidence_curves.csv"), index=False)

    w = where_to_prove()
    w.to_csv(os.path.join(OUT, "where_to_prove.csv"), index=False)

    sens = sensitivity(bench)
    sens.to_csv(os.path.join(OUT, "sensitivity.csv"), index=False)

    pub = []
    for (b, outcome), rate in bench.items():
        exp_events = rate * ILLUSTRATIVE_MILES
        pub.append({"benchmark": b, "outcome": outcome, "illustrative_miles": ILLUSTRATIVE_MILES,
                    "expected_human_events_in_those_miles": exp_events,
                    "prob_humans_also_have_zero": np.exp(-exp_events),
                    "zero_event_miles_needed_95pct": zero_event_miles(rate),
                    "share_of_needed_miles_done": ILLUSTRATIVE_MILES / zero_event_miles(rate)})
    pub = pd.DataFrame(pub)
    pub.to_csv(os.path.join(OUT, "public_miles_check.csv"), index=False)

    pd.set_option("display.width", 200)
    pd.set_option("display.float_format", lambda x: f"{x:,.4g}")
    print("MILES TO PROVE (80% power, one-sided 5%)\n",
          mtp.pivot_table(index=["benchmark", "outcome"], columns="improvement", values="miles_to_prove").to_string())
    print("\nZERO-EVENT MILES\n", mtp.drop_duplicates(["benchmark", "outcome"])[["benchmark", "outcome", "zero_event_miles"]].to_string(index=False))
    c = pd.DataFrame(curves)
    for m in [1e6, 1e7, 1e8, 1e9]:
        i = np.argmin(np.abs(np.log(miles) - np.log(m)))
        sub = c[c["miles"] == miles[i]]
        print(f"\nP(AV safer) after {miles[i]:,.0f} miles\n",
              sub.pivot_table(index=["outcome", "av_truth"], columns="judged_against", values="prob_av_safer").to_string())
    print("\nWHERE TO PROVE IT FIRST\n", w.to_string(index=False))
    print("\nSENSITIVITY\n", sens.to_string(index=False))
    print("\nILLUSTRATIVE ~48k MILES\n", pub.to_string(index=False))


if __name__ == "__main__":
    main()
