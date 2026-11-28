"""Day 3b: unimpaired-driver benchmark, condition-specific rates, and the bias finding.

    python3 src/day3_conditions.py

Inputs
  data/clean/crashes_clean.csv          corridor main-lane crashes (day 2)
  data/clean/exposure_county_year.csv   truck-miles (day 2)
  data/clean/units_crash_flags.csv      crash counts by truck/other driver impairment and fault (from CRIS unit-level data)
  data/clean/qie_units_by_condition.csv drivers in two-vehicle crashes with exactly one driver at fault,
                                        by role, vehicle, light, surface, area (from CRIS unit-level data)

How truck-miles are split by condition (quasi-induced exposure)
  Truck-miles are only known in total, not by day/night or wet/dry. In two-vehicle crashes where exactly
  one driver had a contributing factor, the other driver was effectively "in the wrong place at the wrong
  time". Where those not-at-fault trucks were is used as an estimate of where truck-miles are driven
  (Stamatiadis and Deacon, 1997). Uncertainty in those shares is carried through with Dirichlet draws.

Outputs
  outputs/benchmark_unimpaired.csv
  outputs/condition_rates.csv
  outputs/bias_finding.csv
"""

import os

import numpy as np
import pandas as pd
from scipy.stats import chi2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN, OUT = os.path.join(ROOT, "data", "clean"), os.path.join(ROOT, "outputs")
RNG = np.random.default_rng(45)
DRAWS = 4000


def pci(n):
    return (0.0 if n == 0 else chi2.ppf(0.025, 2 * n) / 2), chi2.ppf(0.975, 2 * n + 2) / 2


def unimpaired(flags, truck_m):
    """Waabi's stated bar: as safe as a licensed and unimpaired human driver.
    Remove crashes where the truck driver was impaired (alcohol, drugs, fatigue/asleep, medication, illness,
    or a positive test). Crashes caused by other impaired drivers stay in: an AV would still meet them."""
    rows = []
    for label, sel in [
        ("all human truck drivers", flags.index == flags.index),
        ("unimpaired truck drivers", flags["truck_impaired"] != "TI"),
        ("no impaired driver involved", (flags["truck_impaired"] != "TI") & (flags["other_impaired"] != "OI")),
    ]:
        f = flags[sel]
        n, ka = int(f["crashes"].sum()), int(f.loc[f["ka"] == "KA", "crashes"].sum())
        fat = int(f.loc[f["tier"] == "fatal", "crashes"].sum())
        rows.append({"benchmark": label, "crashes": n, "rate_per_M": n / truck_m,
                     "ka_crashes": ka, "ka_per_100M": ka / truck_m * 100,
                     "fatal_crashes": fat, "fatal_per_100M": fat / truck_m * 100})
    out = pd.DataFrame(rows)
    base = out.iloc[0]
    out["ka_vs_all_pct"] = (out["ka_per_100M"] / base["ka_per_100M"] - 1) * 100
    out["fatal_vs_all_pct"] = (out["fatal_per_100M"] / base["fatal_per_100M"] - 1) * 100

    # who had a contributing factor
    tf = int(flags.loc[flags["truck_at_fault"] == "TF", "crashes"].sum())
    of_only = int(flags.loc[(flags["truck_at_fault"] != "TF") & (flags["other_at_fault"] == "OF"), "crashes"].sum())
    tot = int(flags["crashes"].sum())
    fault = {"truck driver had a contributing factor": tf / tot,
             "only the other driver had one": of_only / tot,
             "nobody listed": 1 - (tf + of_only) / tot}
    return out, fault


def condition_rates(crashes, qie, truck_m):
    c = crashes[(crashes["light"] != "unknown") & (crashes["surface"] != "unknown")].copy()
    c["light2"] = np.where(c["light"] == "daylight", "daylight", "dark/twilight")
    c["area"] = np.where(c["rural"], "rural", "urban")
    cells = ["light2", "surface", "area"]
    counts = c.groupby(cells).agg(crashes=("crash_id", "size"), ka=("serious_or_fatal", "sum")).reset_index()

    ex = qie[(qie["role"] == "notatfault") & (qie["vehicle"] == "truck")].rename(columns={"light": "light2"})
    counts = counts.merge(ex[["light2", "surface", "area", "units"]], on=cells, how="left").fillna({"units": 0})
    share = counts["units"] / counts["units"].sum()
    draws = RNG.dirichlet(counts["units"].to_numpy() + 0.5, size=DRAWS)  # Jeffreys prior

    # scale to the crashes with known conditions (a small number have unknown light/surface)
    miles_known = truck_m * len(c) / len(crashes)
    counts["exposure_share"] = share
    counts["truck_miles_m"] = share * miles_known
    for y, lab in [("crashes", "rate_per_M"), ("ka", "ka_per_100M")]:
        k = 1 if y == "crashes" else 100
        counts[lab] = counts[y] / counts["truck_miles_m"] * k
        sims = RNG.poisson(counts[y].to_numpy(), size=(DRAWS, len(counts))) / (draws * miles_known) * k
        counts[lab + "_lo"] = np.percentile(sims, 2.5, axis=0)
        counts[lab + "_hi"] = np.percentile(sims, 97.5, axis=0)
    counts.to_csv(os.path.join(OUT, "condition_rates.csv"), index=False)
    return counts, draws, miles_known


def margin(counts, col):
    g = counts.groupby(col).agg(crashes=("crashes", "sum"), ka=("ka", "sum"), truck_miles_m=("truck_miles_m", "sum"))
    g["rate_per_M"] = g["crashes"] / g["truck_miles_m"]
    g["ka_per_100M"] = g["ka"] / g["truck_miles_m"] * 100
    g["exposure_share"] = g["truck_miles_m"] / g["truck_miles_m"].sum()
    return g


def bias(counts, draws, crashes, truck_m, unimp, segments):
    """A/B test of two benchmark models for an illustrative first driverless ODD: daylight, rural.

    Model A (naive): all human truck driving on the corridor.
    Model B (matched): human truck driving in the same conditions as the AV.

    Location uses measured data: crashes located on rural road segments / truck-miles on those same segments
    (TxDOT rural/urban code, from day3_segments.py). Quasi-induced exposure is only used for what has no
    measured exposure: the daylight share within rural driving. (QIE flattens differences in crash
    frequency between busy and quiet roads, because not-at-fault involvement also rises with traffic density,
    so it is not used for location.)
    """
    rural = segments[segments["area"] == "rural"]
    n_r = {"crashes": rural["crashes"].sum(), "ka": rural["ka"].sum()}
    m_r = rural["truck_miles_m"].sum()

    rc = counts["area"] == "rural"
    day = rc & (counts["light2"] == "daylight")
    rows = []
    for y, k, lab in [("crashes", 1, "any crash (per M truck-miles)"), ("ka", 100, "serious or fatal (per 100M)")]:
        n_all = len(crashes) if y == "crashes" else int(crashes["serious_or_fatal"].sum())
        naive = n_all / truck_m * k
        rural_rate = n_r[y] / m_r * k
        # daylight multiplier within rural driving: rate(rural daylight) / rate(rural), from QIE cells
        mult = (counts.loc[day, y].sum() / counts.loc[day, "exposure_share"].sum()) / \
               (counts.loc[rc, y].sum() / counts.loc[rc, "exposure_share"].sum())
        matched = rural_rate * mult

        # uncertainty: Poisson crash counts + Dirichlet exposure shares
        cy = counts[y].to_numpy()
        sim_c = RNG.poisson(cy, size=(DRAWS, len(cy)))
        d_day, d_r = draws[:, day.to_numpy()].sum(1), draws[:, rc.to_numpy()].sum(1)
        sim_mult = (sim_c[:, day.to_numpy()].sum(1) / d_day) / (sim_c[:, rc.to_numpy()].sum(1) / d_r)
        sim_matched = RNG.poisson(n_r[y], DRAWS) / m_r * k * sim_mult
        sim_naive = RNG.poisson(n_all, DRAWS) / truck_m * k
        gap = (sim_naive / sim_matched - 1) * 100
        rows.append({"metric": lab, "A_naive_all_conditions": naive,
                     "rural_segments_only": rural_rate, "daylight_multiplier_within_rural": mult,
                     "B_matched_daylight_rural": matched,
                     "B_ci_low": np.percentile(sim_matched, 2.5), "B_ci_high": np.percentile(sim_matched, 97.5),
                     "naive_overstates_human_risk_by_pct": (naive / matched - 1) * 100,
                     "gap_ci_low_pct": np.percentile(gap, 2.5), "gap_ci_high_pct": np.percentile(gap, 97.5),
                     "rural_share_of_truck_miles": m_r / segments["truck_miles_m"].sum()})
    out = pd.DataFrame(rows)
    # Waabi's own bar adds "unimpaired": apply the corridor-wide unimpaired ratio on top
    r = unimp.set_index("benchmark")
    ratio_any = r.loc["unimpaired truck drivers", "rate_per_M"] / r.loc["all human truck drivers", "rate_per_M"]
    ratio_ka = r.loc["unimpaired truck drivers", "ka_per_100M"] / r.loc["all human truck drivers", "ka_per_100M"]
    out["B_matched_and_unimpaired"] = out["B_matched_daylight_rural"] * np.array([ratio_any, ratio_ka])
    out["naive_vs_matched_unimpaired_pct"] = (out["A_naive_all_conditions"] / out["B_matched_and_unimpaired"] - 1) * 100
    out.to_csv(os.path.join(OUT, "bias_finding.csv"), index=False)
    return out


def main():
    crashes = pd.read_csv(os.path.join(CLEAN, "crashes_clean.csv"))
    exp = pd.read_csv(os.path.join(CLEAN, "exposure_county_year.csv"))
    flags = pd.read_csv(os.path.join(CLEAN, "units_crash_flags.csv"))
    qie = pd.read_csv(os.path.join(CLEAN, "qie_units_by_condition.csv"))
    truck_m = exp["truck_miles"].sum() / 1e6
    assert int(flags["crashes"].sum()) == len(crashes), "unit-level flags should cover every corridor main-lane crash"

    unimp, fault = unimpaired(flags, truck_m)
    unimp.to_csv(os.path.join(OUT, "benchmark_unimpaired.csv"), index=False)
    counts, draws, miles_known = condition_rates(crashes, qie, truck_m)
    segments = pd.read_csv(os.path.join(OUT, "segments.csv"))
    b = bias(counts, draws, crashes, truck_m, unimp, segments)

    pd.set_option("display.width", 180)
    pd.set_option("display.float_format", lambda x: f"{x:,.3f}")
    print("UNIMPAIRED BENCHMARK\n", unimp.to_string(index=False))
    print("\nWHO HAD A CONTRIBUTING FACTOR\n", {k: f"{v:.1%}" for k, v in fault.items()})
    print("\nCONDITION RATES (cells)\n", counts.to_string(index=False))
    for col in ["light2", "surface", "area"]:
        print(f"\nBY {col.upper()}\n", margin(counts, col).to_string())
    print("\nBIAS FINDING (A naive vs B matched)\n", b.to_string(index=False))


if __name__ == "__main__":
    main()
