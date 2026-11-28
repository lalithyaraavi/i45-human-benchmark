"""Side-by-side results for every corridor that has been run.

    python3 run_all.py && CORRIDOR=i10 python3 run_all.py
    python3 src/compare_corridors.py

Output
  outputs/corridor_comparison.csv   one row per metric, one column per corridor
"""

import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORRIDORS = [("I-45 Dallas-Houston", os.path.join(ROOT, "outputs")),
             ("I-10 Houston-San Antonio", os.path.join(ROOT, "outputs", "i10"))]
KA = "serious or fatal (per 100M)"
ANY = "any crash (per M truck-miles)"


def metrics(out):
    r = lambda f: pd.read_csv(os.path.join(out, f))  # noqa: E731
    sev = r("benchmark_severity.csv").set_index("group")
    bias = r("bias_finding.csv").set_index("metric")
    meas = r("measured_bias_check.csv").set_index("metric")
    mexp = r("measured_exposure.csv")
    cond = r("measured_condition_rates.csv")
    cond = cond[cond["exposure"] == "measured"].set_index("condition")
    seg = r("segments.csv")
    area = seg.assign(a=seg["area"].eq("rural").map({True: "rural", False: "urban"})).groupby("a")[
        ["crashes", "truck_miles_m"]].sum()
    mtp = r("miles_to_prove.csv")
    mtp = mtp[(mtp["improvement"] == 0.2) & (mtp["outcome"] == "serious or fatal")].set_index("benchmark")
    where = r("where_to_prove.csv")
    where = where[where["outcome"] == "serious or fatal"].set_index(["area", "light"])["miles_to_prove_20pct"]
    unimp = r("benchmark_unimpaired.csv").set_index("benchmark")
    svm = r("severity_metrics.csv").set_index("model")
    ebv = r("eb_validation.csv")
    ebv = ebv[ebv["outcome"] == "ka"].set_index("method")
    share = lambda m: mexp.loc[mexp["method"].str.startswith(m), "share"].iloc[0]  # noqa: E731

    return {
        "truck-involved crashes, main lanes (2016-2025)": int(sev.loc["any crash", "crashes"]),
        "truck-miles (billions)": sev.loc["any crash", "truck_miles_millions"] / 1000,
        "naive benchmark, any crash per M": bias.loc[ANY, "A_naive_all_conditions"],
        "naive benchmark, serious/fatal per 100M": bias.loc[KA, "A_naive_all_conditions"],
        "rural crash rate per M": area.loc["rural", "crashes"] / area.loc["rural", "truck_miles_m"],
        "urban crash rate per M": area.loc["urban", "crashes"] / area.loc["urban", "truck_miles_m"],
        "matched (daylight, rural), serious/fatal per 100M": bias.loc[KA, "B_matched_daylight_rural"],
        "naive overstates serious/fatal risk by (%)": bias.loc[KA, "naive_overstates_human_risk_by_pct"],
        "  95% interval low (%)": bias.loc[KA, "gap_ci_low_pct"],
        "  95% interval high (%)": bias.loc[KA, "gap_ci_high_pct"],
        "naive overstates serious/fatal, measured exposure (%)": meas.loc[KA, "naive_overstates_by_pct_measured"],
        "unimpaired drivers: change in serious/fatal rate (%)": unimp.loc["unimpaired truck drivers", "ka_vs_all_pct"],
        "daylight share of truck-miles, measured": share("measured: sun position x PennDOT"),
        "daylight share of truck-miles, QIE": share("estimated from crashes (QIE"),
        "wet-road share of truck-miles, measured": share("measured: NOAA hourly rain (this hour or"),
        "wet-road share of truck-miles, QIE": mexp.loc[mexp["measure"].str.startswith("wet")
                                                       & mexp["method"].str.contains("QIE"), "share"].iloc[0],
        "night vs day serious/fatal rate (x)": cond.loc["dark / twilight", "ka_per_100M"] / cond.loc["daylight", "ka_per_100M"],
        "miles to prove 20% safer, serious/fatal, matched + unimpaired (billions)": mtp.loc["matched + unimpaired", "miles_to_prove"] / 1e9,
        "zero-event miles, matched + unimpaired (millions)": mtp.loc["matched + unimpaired", "zero_event_miles"] / 1e6,
        "miles to prove, rural daylight (billions)": where.loc[("rural", "daylight")] / 1e9,
        "miles to prove, urban dark (billions)": where.loc[("urban", "dark/twilight")] / 1e9,
        "severity model AUC (logistic, tested on 2023-2025)": svm.loc["logistic regression", "roc_auc"],
        "EB vs raw: error predicting later serious crashes (EB)": ebv.loc["Empirical Bayes (early years)", "mean_abs_error_predicting_later_counts"],
        "EB vs raw: error predicting later serious crashes (raw)": ebv.loc["raw rate (early years)", "mean_abs_error_predicting_later_counts"],
    }


def main():
    cols = {}
    for name, out in CORRIDORS:
        if os.path.exists(os.path.join(out, "bias_finding.csv")):
            cols[name] = metrics(out)
    table = pd.DataFrame(cols)
    table.index.name = "metric"
    table.to_csv(os.path.join(ROOT, "outputs", "corridor_comparison.csv"))
    pd.set_option("display.width", 200)
    print(table.round(3).to_string())


if __name__ == "__main__":
    main()
