"""Empirical Bayes hotspot ranking (Highway Safety Manual style).

    python3 src/hotspots_eb.py

Problem: a 2-mile site with few truck-miles can post a scary crash rate from a couple of bad years
(regression to the mean). Empirical Bayes blends each site's own count with what a safety performance
function (SPF) predicts for similar sites:

    EB = w * predicted + (1 - w) * observed,   w = 1 / (1 + alpha * predicted)

alpha is the negative binomial over-dispersion. Sites with lots of expected crashes trust their own
history; sites with few lean on the SPF.

Validation (out of time): rank sites on 2016-2020 with (a) raw counts and (b) EB, then check which
ranking better predicts 2021-2025 crashes.

Outputs
  outputs/eb_sites.csv        per site: observed, SPF prediction, EB estimate, excess, ranks
  outputs/eb_spf.csv          SPF coefficients
  outputs/eb_validation.csv   raw vs EB: how well 2016-2020 rankings predict 2021-2025
"""

import os

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy.stats import spearmanr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, CLEAN, OUT = (os.path.join(ROOT, d) for d in ("data/raw", "data/clean", "outputs"))
CORRIDOR = {57: "DALLAS", 71: "ELLIS", 175: "NAVARRO", 82: "FREESTONE", 145: "LEON",
            154: "MADISON", 236: "WALKER", 170: "MONTGOMERY", 102: "HARRIS"}
BIN = 2.0
RU = {1: "rural", 2: "small urban", 3: "urbanized", 4: "large urbanized"}
FORMULA = "{y} ~ C(area, Treatment('rural')) + log_adt_per_lane"


def segment_years():
    """Truck-miles per main-lane segment per year (same imputation as day 2)."""
    r = pd.read_csv(os.path.join(RAW, "roadway_inventory_i45.csv"), dtype={"C_SEC": str})
    kg = r[(r["RDBD_ID"] == "KG") & r["CO"].isin(CORRIDOR)].copy()
    kg["county"] = kg["CO"].map(CORRIDOR)
    base = int(kg["ADT_YEAR"].mode()[0])
    out = {}
    for y in range(2016, 2026):
        k = base - y
        if k == 0:
            adt = kg["ADT_CUR"].astype(float)
        else:
            col = f"HY_{k}"
            ratio = (kg[col] / kg["ADT_CUR"]).where(kg[col] > 0)
            cr = ratio.groupby(kg["county"]).transform("median").fillna(ratio.median())
            adt = kg[col].where(kg[col] > 0, kg["ADT_CUR"] * cr)
        out[y] = kg["LEN_SEC"] * adt * kg["TRK_AADT_PCT"] / 100 * 365 / 1e6
    tm = pd.DataFrame(out)
    kg["site"] = kg["C_SEC"] + "|" + (kg["BMP"] // BIN).astype(int).astype(str)
    return kg, tm


def site_table(kg, tm, crashes, years):
    w = kg["LEN_SEC"]
    s = pd.DataFrame({"site": kg["site"], "county": kg["county"], "c_sec": kg["C_SEC"], "bmp": kg["BMP"],
                      "emp": kg["EMP"], "miles": w, "w_lanes": kg["NUM_LANES"] * w, "w_adt": kg["ADT_CUR"] * w,
                      "ru": kg["RU"], "truck_miles_m": tm[years].sum(axis=1)})
    g = s.groupby("site").agg(county=("county", "first"), c_sec=("c_sec", "first"), bmp=("bmp", "min"),
                              emp=("emp", "max"), miles=("miles", "sum"), w_lanes=("w_lanes", "sum"),
                              w_adt=("w_adt", "sum"), truck_miles_m=("truck_miles_m", "sum"),
                              ru=("ru", lambda x: x.mode()[0]))
    g["lanes"], g["adt"] = g["w_lanes"] / g["miles"], g["w_adt"] / g["miles"]
    g["area"] = g["ru"].map(RU).replace({"urbanized": "large urbanized"})
    g["log_adt_per_lane"] = np.log(g["adt"] / g["lanes"])
    cr = crashes[crashes["year"].isin(years)].dropna(subset=["milepoint"]).copy()
    cr["site"] = (cr["control_section"].str[:4] + "-" + cr["control_section"].str[4:] + "|"
                  + (cr["milepoint"] // BIN).astype(int).astype(str))
    cnt = cr.groupby("site").agg(crashes=("crash_id", "size"), ka=("serious_or_fatal", "sum"),
                                 lat=("lat", "median"), lon=("lon", "median"))
    g = g.join(cnt).fillna({"crashes": 0, "ka": 0})
    return g[(g["miles"] >= 0.5) & (g["truck_miles_m"] > 0)].drop(columns=["w_lanes", "w_adt"])


def fit_spf(g, y):
    off = np.log(g["truck_miles_m"])
    nb = smf.negativebinomial(FORMULA.format(y=y), data=g, offset=off).fit(disp=0, maxiter=200)
    alpha = max(float(nb.params["alpha"]), 1e-6)
    m = smf.glm(FORMULA.format(y=y), data=g, family=sm.families.NegativeBinomial(alpha=alpha), offset=off).fit()
    return m, alpha


def eb(g, y, m, alpha):
    mu = m.predict(g, offset=np.log(g["truck_miles_m"]))
    w = 1 / (1 + alpha * mu)
    return mu, w, w * mu + (1 - w) * g[y]


def main():
    crashes = pd.read_csv(os.path.join(CLEAN, "crashes_clean.csv"), dtype={"control_section": str})
    kg, tm = segment_years()
    allyrs = list(range(2016, 2026))
    g = site_table(kg, tm, crashes, allyrs)

    spf_rows = []
    for y in ["crashes", "ka"]:
        m, alpha = fit_spf(g, y)
        mu, w, est = eb(g, y, m, alpha)
        g[f"{y}_spf"], g[f"{y}_weight_on_spf"], g[f"{y}_eb"] = mu, w, est
        g[f"{y}_excess"] = est - mu
        g[f"{y}_eb_rate"] = est / g["truck_miles_m"] * (1 if y == "crashes" else 100)
        g[f"{y}_raw_rate"] = g[y] / g["truck_miles_m"] * (1 if y == "crashes" else 100)
        ci = m.conf_int()
        for t in m.params.index:
            spf_rows.append({"outcome": y, "term": t, "coef": m.params[t], "rate_ratio": np.exp(m.params[t]),
                             "ci_low": np.exp(ci.loc[t, 0]), "ci_high": np.exp(ci.loc[t, 1]),
                             "p_value": m.pvalues[t], "alpha": alpha})
    g["rank_raw_rate"] = g["crashes_raw_rate"].rank(ascending=False, method="first")
    g["rank_eb_excess"] = g["crashes_excess"].rank(ascending=False, method="first")
    g["rank_ka_eb_excess"] = g["ka_excess"].rank(ascending=False, method="first")
    g.reset_index().to_csv(os.path.join(OUT, "eb_sites.csv"), index=False)
    pd.DataFrame(spf_rows).to_csv(os.path.join(OUT, "eb_spf.csv"), index=False)

    # out-of-time validation: rank on 2016-2020, score on 2021-2025
    early, late = site_table(kg, tm, crashes, allyrs[:5]), site_table(kg, tm, crashes, allyrs[5:])
    early = early.join(late[["crashes", "ka", "truck_miles_m"]], rsuffix="_late", how="inner")
    val = []
    for y in ["crashes", "ka"]:
        m, alpha = fit_spf(early, y)
        mu, w, est = eb(early, y, m, alpha)
        late_rate = early[f"{y}_late"] / early["truck_miles_m_late"]
        cands = {
            "raw rate (early years)": early[y] / early["truck_miles_m"],
            "SPF prediction only": mu / early["truck_miles_m"],
            "Empirical Bayes (early years)": est / early["truck_miles_m"],
        }
        n_top = 15
        late_top = set(late_rate.sort_values(ascending=False).index[:n_top])
        for name, score in cands.items():
            top = score.sort_values(ascending=False).index[:n_top]
            err = (score * early["truck_miles_m_late"] - early[f"{y}_late"])
            val.append({"outcome": y, "method": name,
                        "spearman_vs_later_rate": spearmanr(score, late_rate).correlation,
                        f"top{n_top}_overlap_with_later_top{n_top}": len(set(top) & late_top),
                        "later_crashes_at_flagged_sites": int(early.loc[top, f"{y}_late"].sum()),
                        "mean_abs_error_predicting_later_counts": float(np.abs(err).mean()),
                        "n_sites": len(early)})
    val = pd.DataFrame(val)
    val.to_csv(os.path.join(OUT, "eb_validation.csv"), index=False)

    pd.set_option("display.width", 200)
    pd.set_option("display.float_format", lambda x: f"{x:,.3f}")
    print("SPF\n", pd.DataFrame(spf_rows).to_string(index=False))
    cols = ["county", "c_sec", "bmp", "emp", "truck_miles_m", "crashes", "crashes_spf", "crashes_eb",
            "crashes_excess", "crashes_raw_rate", "crashes_eb_rate", "crashes_weight_on_spf", "area"]
    print("\nTOP 10 BY RAW RATE\n", g.sort_values("crashes_raw_rate", ascending=False)[cols].head(10).to_string())
    print("\nTOP 10 BY EB EXCESS\n", g.sort_values("crashes_excess", ascending=False)[cols].head(10).to_string())
    kcols = ["county", "c_sec", "bmp", "emp", "truck_miles_m", "ka", "ka_spf", "ka_eb", "ka_excess",
             "ka_raw_rate", "ka_eb_rate", "ka_weight_on_spf", "area"]
    print("\nTOP 10 SERIOUS/FATAL BY RAW RATE\n", g.sort_values("ka_raw_rate", ascending=False)[kcols].head(10).to_string())
    print("\nTOP 10 SERIOUS/FATAL BY EB EXCESS\n", g.sort_values("ka_excess", ascending=False)[kcols].head(10).to_string())
    print("\nVALIDATION (rank on 2016-2020, check 2021-2025)\n", val.to_string(index=False))


if __name__ == "__main__":
    main()
