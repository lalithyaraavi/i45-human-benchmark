"""Which crash scenarios should a simulator test first?

Every truck crash on the corridor is put in a cell: crash type x light x road surface (5 x 2 x 2 = 20 cells).
For each cell:

  - serious crashes per 100M truck-miles driven in that condition. Truck-miles in a condition come from the
    measured exposure step: total truck-miles x daylight (or dark) share x dry (or wet) share. Light and surface
    are treated as independent, which is close enough for ranking.
  - share of crashes in the cell that are serious or fatal, shrunk toward the corridor average with a beta prior
    (same idea as the Empirical Bayes hotspots), so a cell with 6 crashes and 2 serious ones doesn't top the list.
  - share of all serious crashes on the corridor.

Priority = serious crashes per 100M truck-miles in that condition. It answers "per mile driven in this condition,
how often does this kind of crash end in serious injury or death", which is what a scenario test plan needs.

Outputs
  outputs/scenario_priorities.csv
"""

import os

import numpy as np
import pandas as pd
from scipy import stats

from corridor import CLEAN, OUT

PRIOR_STRENGTH = 60  # pseudo-crashes in the beta prior; about the size of a small cell


def exposure_shares():
    m = pd.read_csv(os.path.join(OUT, "measured_exposure.csv"))
    day = m.loc[m["method"].str.startswith("measured: sun position x PennDOT"), "share"].iloc[0]
    wet = m.loc[m["method"].str.startswith("measured: NOAA hourly rain (this hour or"), "share"].iloc[0]
    return {"daylight": day, "dark/twilight": 1 - day}, {"dry": 1 - wet, "wet": wet}


def build():
    c = pd.read_csv(os.path.join(CLEAN, "crashes_clean.csv"))
    c = c[(c["light"] != "unknown") & (c["surface"] != "unknown")].copy()
    c["light"] = np.where(c["light"] == "daylight", "daylight", "dark/twilight")
    c["surface"] = np.where(c["surface"] == "dry", "dry", "wet")
    truck_miles_m = pd.read_csv(os.path.join(OUT, "benchmark_severity.csv")).set_index("group").loc[
        "any crash", "truck_miles_millions"]
    light_share, surface_share = exposure_shares()

    cells = (c.groupby(["collision", "light", "surface"])
              .agg(crashes=("crash_id", "size"), serious=("serious_or_fatal", "sum")).reset_index())
    base = cells["serious"].sum() / cells["crashes"].sum()
    a0, b0 = PRIOR_STRENGTH * base, PRIOR_STRENGTH * (1 - base)

    cells["exposure_m"] = [truck_miles_m * light_share[l] * surface_share[s]
                           for l, s in zip(cells["light"], cells["surface"])]
    cells["crash_rate_per_M"] = cells["crashes"] / cells["exposure_m"]
    cells["serious_per_100M"] = cells["serious"] / cells["exposure_m"] * 100
    lo, hi = [], []
    for k, m in zip(cells["serious"], cells["exposure_m"]):  # exact Poisson interval
        lo.append(0 if k == 0 else stats.chi2.ppf(0.025, 2 * k) / 2 / m * 100)
        hi.append(stats.chi2.ppf(0.975, 2 * k + 2) / 2 / m * 100)
    cells["serious_per_100M_low"], cells["serious_per_100M_high"] = lo, hi
    cells["serious_share_raw"] = cells["serious"] / cells["crashes"]
    cells["serious_share_shrunk"] = (cells["serious"] + a0) / (cells["crashes"] + a0 + b0)
    cells["severity_vs_average"] = cells["serious_share_shrunk"] / base
    cells["share_of_all_serious"] = cells["serious"] / cells["serious"].sum()

    cells = cells.sort_values("serious_per_100M", ascending=False).reset_index(drop=True)
    cells.insert(0, "rank", range(1, len(cells) + 1))
    top_cut = cells["share_of_all_serious"].cumsum()
    cells["tier"] = np.select([top_cut.shift(fill_value=0) < 0.5, cells["serious"] >= 3],
                              ["test first", "test next"], "background")
    cells["scenario"] = (cells["collision"] + ", " + cells["light"] + ", " + cells["surface"] + " road")
    return cells, base


def main():
    cells, base = build()
    cells.to_csv(os.path.join(OUT, "scenario_priorities.csv"), index=False)
    pd.set_option("display.width", 200)
    print(f"corridor serious share {base:.3f}")
    print(cells[["rank", "scenario", "crashes", "serious", "serious_per_100M", "serious_share_shrunk",
                 "share_of_all_serious", "tier"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
