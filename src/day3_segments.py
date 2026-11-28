"""Day 3a: segment-level crash model.

Splits the corridor main lanes into ~2-mile sites, counts truck-involved crashes on each, and fits a
negative binomial regression with truck-miles as the exposure offset.

    python3 src/day3_segments.py

Outputs
  outputs/segments.csv            one row per ~2-mile site: truck-miles, crashes, rates, road features, location
  outputs/segment_model.csv       incidence rate ratios (any crash, serious/fatal)
"""

import os

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, CLEAN, OUT = (os.path.join(ROOT, d) for d in ("data/raw", "data/clean", "outputs"))
YEARS = list(range(2016, 2026))
CORRIDOR = {57: "DALLAS", 71: "ELLIS", 175: "NAVARRO", 82: "FREESTONE", 145: "LEON",
            154: "MADISON", 236: "WALKER", 170: "MONTGOMERY", 102: "HARRIS"}
BIN_MILES = 2.0
# TxDOT rural/urban code: 1 rural, 2 small urban, 3 urbanized, 4 large urbanized
RU_LABEL = {1: "rural", 2: "small urban", 3: "urbanized", 4: "large urbanized"}


def segment_exposure():
    """10-year truck-miles for every main-lane segment (same imputation as day 2)."""
    r = pd.read_csv(os.path.join(RAW, "roadway_inventory_i45.csv"), dtype={"C_SEC": str})
    kg = r[(r["RDBD_ID"] == "KG") & r["CO"].isin(CORRIDOR)].copy()
    kg["county"] = kg["CO"].map(CORRIDOR)
    base = int(kg["ADT_YEAR"].mode()[0])
    total = np.zeros(len(kg))
    for y in YEARS:
        k = base - y
        if k == 0:
            adt = kg["ADT_CUR"].astype(float)
        else:
            col = f"HY_{k}"
            ratio = (kg[col] / kg["ADT_CUR"]).where(kg[col] > 0)
            cr = ratio.groupby(kg["county"]).transform("median").fillna(ratio.median())
            adt = kg[col].where(kg[col] > 0, kg["ADT_CUR"] * cr)
        total += (kg["LEN_SEC"] * adt * kg["TRK_AADT_PCT"] / 100 * 365).to_numpy()
    kg["truck_miles_10y"] = total
    kg["bin"] = (kg["BMP"] // BIN_MILES).astype(int)
    kg["site"] = kg["C_SEC"] + "|" + kg["bin"].astype(str)
    return kg


def build_sites(kg, crashes):
    w = kg["LEN_SEC"]
    g = kg.assign(
        w_lanes=kg["NUM_LANES"] * w, w_speed=kg["SPD_MAX"] * w, w_adt=kg["ADT_CUR"] * w,
        w_trk=kg["TRK_AADT_PCT"] * w, w_rural=(kg["RU"] == 1) * w,
    ).groupby("site").agg(
        county=("county", "first"), c_sec=("C_SEC", "first"), bmp=("BMP", "min"), emp=("EMP", "max"),
        miles=("LEN_SEC", "sum"), truck_miles=("truck_miles_10y", "sum"),
        w_lanes=("w_lanes", "sum"), w_speed=("w_speed", "sum"), w_adt=("w_adt", "sum"),
        w_trk=("w_trk", "sum"), w_rural=("w_rural", "sum"), ru_mode=("RU", lambda s: s.mode()[0]),
    )
    for c, n in [("lanes", "w_lanes"), ("speed_limit", "w_speed"), ("adt", "w_adt"),
                 ("truck_pct", "w_trk"), ("rural_share", "w_rural")]:
        g[c] = g[n] / g["miles"]
    g = g.drop(columns=[c for c in g.columns if c.startswith("w_")])
    g["area"] = g["ru_mode"].map(RU_LABEL)

    # attach crashes: "050003" + milepoint -> "0500-03" site bin
    cr = crashes.dropna(subset=["milepoint"]).copy()
    cr["c_sec"] = cr["control_section"].str[:4] + "-" + cr["control_section"].str[4:]
    cr["site"] = cr["c_sec"] + "|" + (cr["milepoint"] // BIN_MILES).astype(int).astype(str)
    matched = cr["site"].isin(g.index)
    counts = cr[matched].groupby("site").agg(
        crashes=("crash_id", "size"), ka=("serious_or_fatal", "sum"),
        lat=("lat", "median"), lon=("lon", "median"))
    g = g.join(counts).fillna({"crashes": 0, "ka": 0})
    g = g[(g["miles"] >= 0.5) & (g["truck_miles"] > 0)].copy()
    g["truck_miles_m"] = g["truck_miles"] / 1e6
    g["rate_per_M"] = g["crashes"] / g["truck_miles_m"]
    g["ka_rate_per_100M"] = g["ka"] / g["truck_miles_m"] * 100
    g["adt_per_lane"] = g["adt"] / g["lanes"]
    print(f"crashes with a milepoint: {len(cr)}; matched to a site: {matched.sum()} ({matched.mean():.1%})")
    print(f"sites: {len(g)}, covering {g['miles'].sum():.0f} main-lane miles")
    return g


def fit(g):
    g = g.copy()
    g["log_adt_per_lane"] = np.log(g["adt_per_lane"])
    g["urban"] = (g["rural_share"] < 0.5).astype(int)
    g["speed_75"] = (g["speed_limit"] >= 72.5).astype(int)
    formula = "{y} ~ log_adt_per_lane + truck_pct + urban + speed_75"
    rows = []
    for y, label in [("crashes", "any crash"), ("ka", "serious or fatal")]:
        # estimate the NB dispersion first, then refit as a GLM with that alpha
        nb = smf.negativebinomial(formula.format(y=y), data=g, offset=np.log(g["truck_miles_m"])).fit(disp=0)
        alpha = float(nb.params["alpha"])
        m = smf.glm(formula.format(y=y), data=g, family=sm.families.NegativeBinomial(alpha=alpha),
                    offset=np.log(g["truck_miles_m"])).fit()
        ci = m.conf_int()
        for term in m.params.index:
            if term == "Intercept":
                continue
            rows.append({"outcome": label, "term": term, "rate_ratio": np.exp(m.params[term]),
                         "ci_low": np.exp(ci.loc[term, 0]), "ci_high": np.exp(ci.loc[term, 1]),
                         "p_value": m.pvalues[term], "alpha": alpha, "n_sites": int(m.nobs)})
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(OUT, "segment_model.csv"), index=False)
    return res


def main():
    crashes = pd.read_csv(os.path.join(CLEAN, "crashes_clean.csv"), dtype={"control_section": str})
    kg = segment_exposure()
    sites = build_sites(kg, crashes)
    sites.reset_index().to_csv(os.path.join(OUT, "segments.csv"), index=False)
    res = fit(sites)
    pd.set_option("display.width", 160)
    pd.set_option("display.float_format", lambda x: f"{x:,.3f}")
    print("\nMODEL (rate ratios; offset = truck-miles)\n", res.to_string(index=False))
    top = sites[sites["truck_miles_m"] > 20].sort_values("rate_per_M", ascending=False)
    print("\nHIGHEST-RATE SITES (>20M truck-miles)\n",
          top[["county", "c_sec", "bmp", "emp", "truck_miles_m", "crashes", "rate_per_M", "ka", "area",
               "lanes", "speed_limit"]].head(10).to_string())
    print("\nBY AREA TYPE\n", sites.groupby("area").apply(
        lambda d: pd.Series({"miles": d.miles.sum(), "truck_miles_m": d.truck_miles_m.sum(),
                             "crashes": d.crashes.sum(), "ka": d.ka.sum(),
                             "rate_per_M": d.crashes.sum() / d.truck_miles_m.sum(),
                             "ka_per_100M": d.ka.sum() / d.truck_miles_m.sum() * 100})).to_string())


if __name__ == "__main__":
    main()
