"""Measured exposure: how much truck travel happens in daylight and on wet roads, without using crash data.

    python3 src/measured_exposure.py

Day 3 estimated these shares from crash records (quasi-induced exposure, QIE). This script measures
them independently and compares.

Daylight
  - Hourly truck profile: share of daily trucks in each clock hour on interstates, from continuous
    vehicle classifiers (PennDOT 2023 Traffic Data, Table 360, Maintenance Functional Class A).
    Pennsylvania is a proxy for Texas: the shape of a truck day (overnight low, afternoon peak) is similar
    on long-haul interstates, and the sensitivity check uses a flat 24-hour profile.
  - Sun position: computed for every hour of 2016-2025 at each county's crash-weighted centre,
    with local clock time (America/Chicago, daylight saving included). Daylight = sun above the horizon
    (elevation > -0.833 degrees, the standard sunrise/sunset definition).
  - Each county weighted by its truck-miles in each year.

Wet roads
  - NOAA Local Climatological Data, hourly precipitation, 5 airports along I-45 (Dallas Love Field,
    Corsicana, College Station, Conroe, Houston IAH), 2016-2025. Pulled with
    https://www.ncei.noaa.gov/access/services/data/v1 (dataset=local-climatological-data,
    dataTypes=HourlyPrecipitation) and summarised to data/raw/noaa_wet_share_by_station_year.csv.
  - Wet road hour = measurable or trace rain in that hour or either of the 2 hours before
    (roads stay wet after rain stops). Weighted by the same hourly truck profile.

Outputs
  outputs/measured_exposure.csv     measured vs QIE shares
  outputs/measured_condition_rates.csv  day/night and wet/dry rates using measured exposure
"""

import os
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, CLEAN, OUT = (os.path.join(ROOT, d) for d in ("data/raw", "data/clean", "outputs"))

# PennDOT 2023, Table 360, interstates, hour 1 = 00:00-01:00 (percent of daily trucks)
PENNDOT_TRUCK_HOURLY = np.array([1.70, 1.40, 1.33, 1.49, 1.89, 2.71, 3.89, 4.78, 5.11, 5.36, 5.68, 5.94,
                                 6.10, 6.22, 6.40, 6.57, 6.52, 6.05, 5.14, 4.30, 3.65, 3.09, 2.58, 2.10])
STATION_FOR_COUNTY = {"DALLAS": "Dallas Love Field", "ELLIS": "Dallas Love Field", "NAVARRO": "Corsicana",
                      "FREESTONE": "Corsicana", "LEON": "College Station", "MADISON": "College Station",
                      "WALKER": "Conroe", "MONTGOMERY": "Conroe", "HARRIS": "Houston IAH"}
TZ = ZoneInfo("America/Chicago")


def solar_elevation(lat, lon, when_utc):
    """Sun elevation in degrees (NOAA approximation, accurate to a fraction of a degree).
    when_utc: a pandas DatetimeIndex in UTC (vectorised)."""
    n = when_utc.dayofyear.to_numpy()
    hour = when_utc.hour.to_numpy() + when_utc.minute.to_numpy() / 60
    g = 2 * np.pi / 365 * (n - 1 + (hour - 12) / 24)
    eqt = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g)
                    - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g))
    decl = (0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g) - 0.006758 * np.cos(2 * g)
            + 0.000907 * np.sin(2 * g) - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g))
    tst = hour * 60 + eqt + 4 * lon
    ha = np.radians(tst / 4 - 180)
    phi = np.radians(lat)
    cos_zen = np.sin(phi) * np.sin(decl) + np.cos(phi) * np.cos(decl) * np.cos(ha)
    return 90 - np.degrees(np.arccos(np.clip(cos_zen, -1, 1)))


def daylight_share(lat, lon, year, profile):
    """Truck-weighted share of travel in daylight for one location and year (sampled every 10 minutes).
    The truck profile is applied by local clock hour (daylight saving included)."""
    t = pd.date_range(f"{year}-01-01", f"{year + 1}-01-01", freq="10min", inclusive="left", tz=TZ)
    w = profile[t.hour.to_numpy()]
    el = solar_elevation(lat, lon, t.tz_convert("UTC"))
    return float((w * (el > -0.833)).sum() / w.sum())


def main():
    crashes = pd.read_csv(os.path.join(CLEAN, "crashes_clean.csv"))
    exp = pd.read_csv(os.path.join(CLEAN, "exposure_county_year.csv"))
    noaa = pd.read_csv(os.path.join(RAW, "noaa_wet_share_by_station_year.csv"))
    qie = pd.read_csv(os.path.join(OUT, "condition_rates.csv"))
    centres = crashes.groupby("county")[["lat", "lon"]].median()

    rows = []
    for name, prof in [("PennDOT interstate truck profile", PENNDOT_TRUCK_HOURLY),
                       ("flat 24-hour profile (sensitivity)", np.ones(24))]:
        num = den = 0.0
        for _, e in exp.iterrows():
            lat, lon = centres.loc[e["county"]]
            num += e["truck_miles"] * daylight_share(lat, lon, int(e["year"]), prof)
            den += e["truck_miles"]
        rows.append({"measure": "daylight share of truck-miles", "method": f"measured: sun position x {name}",
                     "share": num / den})
    exp["station"] = exp["county"].map(STATION_FOR_COUNTY)
    m = exp.merge(noaa, on=["station", "year"], how="left")
    rows.append({"measure": "wet-road share of truck-miles",
                 "method": "measured: NOAA hourly rain (this hour or 2 before), truck-weighted",
                 "share": (m["truck_miles"] * m["truck_weighted_wet_road_share"]).sum() / m["truck_miles"].sum()})
    rows.append({"measure": "rain-hour share of truck-miles", "method": "measured: NOAA hourly rain (this hour only)",
                 "share": (m["truck_miles"] * m["truck_weighted_rain_hour_share"]).sum() / m["truck_miles"].sum()})
    q_day = qie.loc[qie["light2"] == "daylight", "exposure_share"].sum()
    q_wet = qie.loc[qie["surface"] == "wet/other", "exposure_share"].sum()
    rows.append({"measure": "daylight share of truck-miles", "method": "estimated from crashes (QIE, day 3)", "share": q_day})
    rows.append({"measure": "wet-road share of truck-miles", "method": "estimated from crashes (QIE, day 3)", "share": q_wet})
    me = pd.DataFrame(rows)
    me.to_csv(os.path.join(OUT, "measured_exposure.csv"), index=False)

    # condition rates with measured exposure (corridor-wide)
    truck_m = exp["truck_miles"].sum() / 1e6
    c = crashes[(crashes["light"] != "unknown") & (crashes["surface"] != "unknown")].copy()
    known = truck_m * len(c) / len(crashes)
    day_share = me.loc[me["method"].str.contains("PennDOT"), "share"].iloc[0]
    wet_share = me.loc[me["method"].str.startswith("measured: NOAA hourly rain (this hour or"), "share"].iloc[0]
    out = []
    for label, sel, share, qshare in [
        ("daylight", c["light"] == "daylight", day_share, q_day),
        ("dark / twilight", c["light"] != "daylight", 1 - day_share, 1 - q_day),
        ("dry", c["surface"] == "dry", 1 - wet_share, 1 - q_wet),
        ("wet", c["surface"] != "dry", wet_share, q_wet),
    ]:
        n, ka = int(sel.sum()), int(c.loc[sel, "serious_or_fatal"].sum())
        for meth, s in [("measured", share), ("QIE estimate", qshare)]:
            miles = known * s
            out.append({"condition": label, "exposure": meth, "share_of_truck_miles": s, "crashes": n, "ka": ka,
                        "rate_per_M": n / miles, "ka_per_100M": ka / miles * 100})
    out = pd.DataFrame(out)
    out.to_csv(os.path.join(OUT, "measured_condition_rates.csv"), index=False)

    # the day 3 headline, redone with the measured daylight share instead of the QIE split
    b = pd.read_csv(os.path.join(OUT, "bias_finding.csv")).set_index("metric")
    rural = c[c["rural"]]
    chk = []
    for key, sub in [("any crash (per M truck-miles)", rural), ("serious or fatal (per 100M)", rural[rural["serious_or_fatal"]])]:
        mult = ((sub["light"] == "daylight").sum() / day_share) / len(sub)
        matched = b.loc[key, "rural_segments_only"] * mult
        chk.append({"metric": key, "naive": b.loc[key, "A_naive_all_conditions"],
                    "matched_with_QIE_daylight": b.loc[key, "B_matched_daylight_rural"],
                    "matched_with_measured_daylight": matched,
                    "naive_overstates_by_pct_QIE": b.loc[key, "naive_overstates_human_risk_by_pct"],
                    "naive_overstates_by_pct_measured": (b.loc[key, "A_naive_all_conditions"] / matched - 1) * 100})
    chk = pd.DataFrame(chk)
    chk.to_csv(os.path.join(OUT, "measured_bias_check.csv"), index=False)
    print(chk.to_string(index=False))

    pd.set_option("display.width", 160)
    pd.set_option("display.float_format", lambda x: f"{x:,.3f}")
    print(me.to_string(index=False))
    print("\n", out.to_string(index=False))


if __name__ == "__main__":
    main()
