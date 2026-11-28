"""Day 2: clean the crash data, build truck miles per year, and compute the human benchmark.

Run from the project folder:
    python3 src/day2_benchmark.py

Inputs
  data/raw/cris_i45_cmv_2016_2025.csv      TxDOT CRIS export (I-45, commercial motor vehicle involved, 2016-2025)
  data/raw/roadway_inventory_i45.csv       TxDOT Roadway Inventory, all I-45 segments (fetch_roadway_inventory.py)

Outputs
  data/clean/crashes_clean.csv             one row per corridor main-lane crash, with grouped fields
  data/clean/exposure_county_year.csv      truck-miles per county per year (main lanes)
  outputs/benchmark_*.csv                  rate tables
"""

import io
import os

import numpy as np
import pandas as pd
from scipy.stats import chi2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
CLEAN = os.path.join(ROOT, "data", "clean")
OUT = os.path.join(ROOT, "outputs")
os.makedirs(CLEAN, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

YEARS = list(range(2016, 2026))

# Dallas-Houston corridor counties. TxDOT county number -> name.
# Galveston (85) is on I-45 but south of Houston, so it is left out.
CORRIDOR = {57: "DALLAS", 71: "ELLIS", 175: "NAVARRO", 82: "FREESTONE", 145: "LEON",
            154: "MADISON", 236: "WALKER", 170: "MONTGOMERY", 102: "HARRIS"}
# north-to-south order, for charts
CORRIDOR_ORDER = ["DALLAS", "ELLIS", "NAVARRO", "FREESTONE", "LEON", "MADISON", "WALKER", "MONTGOMERY", "HARRIS"]

# Share of crashes NOT reported to police, US 2019 (Blincoe et al., NHTSA DOT HS 813 403, Table 1-3).
# PDO 59.7%, injury 31.9%, fatal 0%. Correction factor = 1 / (1 - unreported share).
UNREPORTED = {"fatal": 0.0, "injury": 0.319, "pdo": 0.597}


# ---------------------------------------------------------------- crashes
def load_cris(path):
    """The CRIS export has ~11 lines of disclaimer before the header row."""
    with open(path, encoding="utf-8-sig") as f:
        lines = f.read().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith('"Crash ID"'))
    return pd.read_csv(io.StringIO("\n".join(lines[start:])), dtype=str)


def code(s):
    """'3 - RAIN' -> '3'"""
    return s.fillna("").str.split(" - ").str[0].str.strip()


def group_light(s):
    c = code(s)
    return np.select([c == "1", c.isin(["2", "3", "4"]), c.isin(["5", "6"])],
                     ["daylight", "dark", "dawn/dusk"], "unknown")


def group_weather(s):
    c = code(s)
    return np.select([c.isin(["1", "2"]), c == "3", c.isin(["4", "5", "6", "7", "8"])],
                     ["clear/cloudy", "rain", "other adverse"], "unknown")


def group_surface(s):
    c = code(s)
    return np.select([c == "1", c.isin(["2", "3", "4", "5", "6", "7", "8", "9"])], ["dry", "wet/other"], "unknown")


def group_collision(s):
    s = s.fillna("")
    return np.select(
        [s.str.contains("SIDESWIPE"), s.str.contains("REAR END") | s.str.contains("ONE STOPPED"),
         s.str.startswith("ONE MOTOR VEHICLE"), s.str.startswith("ANGLE")],
        ["sideswipe", "rear end", "single vehicle", "angle"], "other")


def clean_crashes():
    df = load_cris(os.path.join(RAW, "cris_i45_cmv_2016_2025.csv"))
    n_raw = len(df)
    df = df[df["County"].isin(CORRIDOR.values())]
    n_corr = len(df)
    df = df[code(df["Roadway Part"]) == "1"]  # main lanes only, to match main-lane truck miles
    n_main = len(df)

    out = pd.DataFrame({
        "crash_id": df["Crash ID"],
        "year": pd.to_numeric(df["Crash Year"]).astype(int),
        "date": pd.to_datetime(df["Crash Date"]),
        "hour": pd.to_numeric(df["Hour of Day"].str[:2], errors="coerce"),
        "day_of_week": df["Day of Week"],
        "county": df["County"],
        "lat": pd.to_numeric(df["Latitude"], errors="coerce"),
        "lon": pd.to_numeric(df["Longitude"], errors="coerce"),
        "control_section": df["Control Section"],
        "milepoint": pd.to_numeric(df["Control Section Milepoint"], errors="coerce"),
        "kabco": code(df["Crash Severity"]).replace({"99": "U"}),
        "deaths": pd.to_numeric(df["Crash Death Count"], errors="coerce"),
        "serious_injuries": pd.to_numeric(df["Crash Suspected Serious Injury Count"], errors="coerce"),
        "light": group_light(df["Light Condition"]),
        "weather": group_weather(df["Weather Condition"]),
        "surface": group_surface(df["Surface Condition"]),
        "collision": group_collision(df["Manner of Collision"]),
        "work_zone": df["Construction Zone Flag"].eq("Yes"),
        "speed_limit": pd.to_numeric(df["Speed Limit"], errors="coerce"),
        "lanes": pd.to_numeric(df["Number of Lanes"], errors="coerce"),
        "rural": df["Rural Flag"].eq("Yes"),
        "contributing": df["Contributing Factors"],
    })
    out["tier"] = out["kabco"].map({"K": "fatal", "A": "injury", "B": "injury", "C": "injury",
                                    "N": "pdo"}).fillna("unknown")
    out["serious_or_fatal"] = out["kabco"].isin(["K", "A"])
    out.to_csv(os.path.join(CLEAN, "crashes_clean.csv"), index=False)
    print(f"crashes: {n_raw} raw -> {n_corr} in corridor counties -> {n_main} on main lanes")
    return out


# ---------------------------------------------------------------- exposure
def build_exposure():
    """Truck-miles per county per year on main lanes (RDBD_ID == 'KG').

    Each segment has today's traffic count (ADT_CUR, year ADT_YEAR) and past counts in HY_1..HY_9
    (HY_k = k years earlier). About 40% of segments are missing the older counts (HY_5..HY_9).
    Missing values are filled with ADT_CUR times the county's median ratio HY_k / ADT_CUR.
    Truck share (TRK_AADT_PCT) is only available for the current year and is held constant.
    """
    r = pd.read_csv(os.path.join(RAW, "roadway_inventory_i45.csv"))
    kg = r[(r["RDBD_ID"] == "KG") & r["CO"].isin(CORRIDOR)].copy()
    kg["county"] = kg["CO"].map(CORRIDOR)
    base_year = int(kg["ADT_YEAR"].mode()[0])

    rows, fill_log = [], []
    for y in YEARS:
        k = base_year - y
        if k == 0:
            adt = kg["ADT_CUR"].astype(float)
            filled = pd.Series(False, index=kg.index)
        else:
            col = f"HY_{k}"
            ratio = (kg[col] / kg["ADT_CUR"]).where(kg[col] > 0)
            county_ratio = ratio.groupby(kg["county"]).transform("median")
            overall_ratio = ratio.median()
            filled = kg[col].isna() | (kg[col] <= 0)
            adt = kg[col].where(~filled, kg["ADT_CUR"] * county_ratio.fillna(overall_ratio))
        tvmt_day = kg["LEN_SEC"] * adt * kg["TRK_AADT_PCT"] / 100.0
        tmp = pd.DataFrame({"county": kg["county"], "year": y,
                            "truck_miles": tvmt_day * 365.0, "miles": kg["LEN_SEC"],
                            "filled_miles": kg["LEN_SEC"].where(filled, 0.0)})
        rows.append(tmp.groupby(["county", "year"], as_index=False).sum())
        fill_log.append((y, round(float(filled.mean()) * 100, 1)))

    exp = pd.concat(rows, ignore_index=True)
    exp["share_of_miles_imputed"] = (exp["filled_miles"] / exp["miles"]).round(3)
    exp = exp.drop(columns=["filled_miles"])
    exp.to_csv(os.path.join(CLEAN, "exposure_county_year.csv"), index=False)
    print("segments with imputed traffic count, % by year:", fill_log)
    return exp


# ---------------------------------------------------------------- rates
def poisson_ci(n, alpha=0.05):
    """Exact (Garwood) 95% interval for a Poisson count."""
    lo = 0.0 if n == 0 else chi2.ppf(alpha / 2, 2 * n) / 2
    hi = chi2.ppf(1 - alpha / 2, 2 * n + 2) / 2
    return lo, hi


def rate_row(label, n, truck_miles_m, factor=1.0):
    lo, hi = poisson_ci(n)
    return {"group": label, "crashes": int(n), "truck_miles_millions": round(truck_miles_m, 1),
            "rate_per_M": n / truck_miles_m * factor,
            "ci_low": lo / truck_miles_m * factor, "ci_high": hi / truck_miles_m * factor}


def benchmark(crashes, exp):
    total_m = exp["truck_miles"].sum() / 1e6
    tiers = crashes["tier"].value_counts()
    # spread "unknown" severity across tiers in proportion (57 crashes), so totals still add up
    known = tiers.drop("unknown", errors="ignore")
    share = known / known.sum()
    adj = known + share * tiers.get("unknown", 0)

    # 1) severity tiers, reported vs corrected for underreporting
    sev = []
    for name, n_reported in [("any crash", len(crashes))] + list(adj.items()):
        if name == "any crash":
            corrected = sum(adj[t] / (1 - UNREPORTED[t]) for t in adj.index)
        else:
            corrected = n_reported / (1 - UNREPORTED[name])
        row = rate_row(name, round(n_reported), total_m)
        row["rate_corrected_per_M"] = corrected / total_m
        sev.append(row)
    ka = int(crashes["serious_or_fatal"].sum())
    sev.append({**rate_row("serious or fatal (KA)", ka, total_m), "rate_corrected_per_M": ka / total_m})
    sev = pd.DataFrame(sev)
    sev.to_csv(os.path.join(OUT, "benchmark_severity.csv"), index=False)

    # 2) by county
    ec = exp.groupby("county")["truck_miles"].sum() / 1e6
    cc = crashes["county"].value_counts()
    county = pd.DataFrame([rate_row(c, cc.get(c, 0), ec[c]) for c in CORRIDOR_ORDER])
    county["ka_crashes"] = [int(crashes.loc[crashes.county == c, "serious_or_fatal"].sum()) for c in CORRIDOR_ORDER]
    county["ka_rate_per_100M"] = county["ka_crashes"] / county["truck_miles_millions"] * 100
    county.to_csv(os.path.join(OUT, "benchmark_county.csv"), index=False)

    # 3) by year
    ey = exp.groupby("year")["truck_miles"].sum() / 1e6
    cy = crashes["year"].value_counts()
    year = pd.DataFrame([rate_row(str(y), cy.get(y, 0), ey[y]) for y in YEARS])
    year.to_csv(os.path.join(OUT, "benchmark_year.csv"), index=False)

    # 4) crash mix by condition (counts and shares; exposure by condition comes on day 3)
    mix = []
    for col in ["light", "weather", "surface", "collision", "work_zone", "rural"]:
        vc = crashes[col].value_counts()
        ka = crashes.groupby(col)["serious_or_fatal"].mean()
        for k, v in vc.items():
            mix.append({"field": col, "value": str(k), "crashes": int(v),
                        "share": v / len(crashes), "pct_serious_or_fatal": ka[k]})
    mix = pd.DataFrame(mix)
    mix.to_csv(os.path.join(OUT, "crash_mix_by_condition.csv"), index=False)
    return sev, county, year, mix, total_m


def main():
    crashes = clean_crashes()
    exp = build_exposure()
    sev, county, year, mix, total_m = benchmark(crashes, exp)
    pd.set_option("display.width", 160)
    pd.set_option("display.float_format", lambda x: f"{x:,.3f}")
    print(f"\nTotal main-lane truck-miles, corridor, 2016-2025: {total_m:,.0f} million")
    print("\nSEVERITY (per million truck-miles)\n", sev.to_string(index=False))
    print("\nCOUNTY\n", county.to_string(index=False))
    print("\nYEAR\n", year[["group", "crashes", "truck_miles_millions", "rate_per_M"]].to_string(index=False))
    print("\nCRASH MIX\n", mix.to_string(index=False))


if __name__ == "__main__":
    main()
