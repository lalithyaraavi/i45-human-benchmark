"""Build the unit-level summaries used on day 3 from the CRIS unit export.

    python3 src/build_unit_flags.py

Input
  data/raw/cris_i45_units_2016_2025.csv
    Same CRIS query as the crash export (2016-2025, IH0045, commercial motor vehicle involved), exported
    from "Create an Attribute List" with these columns: Crash ID, County, Crash Severity, Crash Year,
    Hour of Day, Light Condition, Manner of Collision, Roadway Part, Rural Flag, Surface Condition,
    Weather Condition, CMV Vehicle Type, Contributing Factor 1-3, Driver Alcohol Result,
    Driver Drug Test Result, Possible Contributing Factor 1-2, Unit Description, Unit Number,
    Vehicle Body Style, Vehicle CMV Flag. One row per unit (38,913 rows).

Outputs
  data/clean/units_crash_flags.csv       crash counts by severity x impairment x fault
  data/clean/qie_units_by_condition.csv  drivers in two-vehicle, one-at-fault crashes, by condition

Definitions
  - Only motor-vehicle units count (trailers, pedestrians, non-contact units are skipped).
  - Truck = Vehicle CMV Flag "Yes". Bus-only crashes are flagged so they can be excluded.
  - At fault = the unit has at least one Contributing Factor (Possible Contributing Factors don't count).
  - Impaired = any contributing or possible contributing factor mentions drinking, under the influence,
    fatigued, asleep, medication or illness, or a positive driver alcohol/drug test.
"""

import io
import os
import re

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, CLEAN = os.path.join(ROOT, "data", "raw"), os.path.join(ROOT, "data", "clean")
CORRIDOR = {"DALLAS", "ELLIS", "NAVARRO", "FREESTONE", "LEON", "MADISON", "WALKER", "MONTGOMERY", "HARRIS"}
IMPAIRED = re.compile(r"DRINKING|UNDER INFLUENCE|FATIGUED|ASLEEP|MEDICATION|\bILL\b")
CF = ["Contributing Factor 1", "Contributing Factor 2", "Contributing Factor 3"]
PCF = ["Possible Contributing Factor 1", "Possible Contributing Factor 2"]


def code(v):
    return str(v).split(" - ")[0].strip()


def light(v):
    c = code(v)
    return "daylight" if c == "1" else "dark/twilight" if c in {"2", "3", "4", "5", "6"} else "unknown"


def surface(v):
    c = code(v)
    return "dry" if c == "1" else "unknown" if c in {"", "99", "No Data", "nan"} else "wet/other"


def tier(v):
    c = code(v)
    return {"K": "fatal", "A": "injury", "B": "injury", "C": "injury", "N": "pdo"}.get(c, "unknown")


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        lines = f.read().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith('"Crash ID"'))
    return pd.read_csv(io.StringIO("\n".join(lines[start:])), dtype=str).fillna("No Data")


def main():
    u = load(os.path.join(RAW, "cris_i45_units_2016_2025.csv"))
    u = u[u["County"].isin(CORRIDOR) & (u["Roadway Part"].map(code) == "1")]
    crash_info = u.groupby("Crash ID").first()
    mv = u[u["Unit Description"].str.startswith("1 - MOTOR VEHICLE")].copy()
    has = lambda cols: mv[cols].apply(lambda r: [v for v in r if v != "No Data"], axis=1)
    mv["cfs"], mv["pcfs"] = has(CF), has(PCF)
    mv["truck"] = mv["Vehicle CMV Flag"].eq("Yes")
    mv["bus"] = mv["CMV Vehicle Type"].str.contains("BUS")
    mv["atfault"] = mv["cfs"].str.len() > 0
    mv["imp"] = (mv.apply(lambda r: any(IMPAIRED.search(v) for v in r["cfs"] + r["pcfs"]), axis=1)
                 | mv["Driver Alcohol Result"].str.startswith("1") | mv["Driver Drug Test Result"].str.startswith("1"))

    rows = []
    for cid, info in crash_info.iterrows():
        units = mv[mv["Crash ID"] == cid]
        t, o = units[units["truck"]], units[~units["truck"]]
        sev = code(info["Crash Severity"])
        rows.append({"tier": tier(info["Crash Severity"]), "ka": "KA" if sev in {"K", "A"} else "-",
                     "truck_impaired": "TI" if t["imp"].any() else "-",
                     "other_impaired": "OI" if o["imp"].any() else "-",
                     "truck_at_fault": "TF" if t["atfault"].any() else "-",
                     "other_at_fault": "OF" if o["atfault"].any() else "-",
                     "vehicles": "multi" if len(units) >= 2 else "single",
                     "truck_unit": "hasTruck" if len(t) else "noTruckUnit",
                     "bus_only": "busOnly" if len(t) and t["bus"].all() else "-"})
    flags = pd.DataFrame(rows).value_counts().rename("crashes").reset_index()
    flags.to_csv(os.path.join(CLEAN, "units_crash_flags.csv"), index=False)

    q = []
    for cid, units in mv.groupby("Crash ID"):
        if len(units) != 2 or units["atfault"].sum() != 1:
            continue
        info = crash_info.loc[cid]
        l, s = light(info["Light Condition"]), surface(info["Surface Condition"])
        if "unknown" in (l, s):
            continue
        area = "rural" if info["Rural Flag"] == "Yes" else "urban"
        for _, x in units.iterrows():
            q.append({"role": "atfault" if x["atfault"] else "notatfault",
                      "vehicle": "truck" if x["truck"] else "other", "light": l, "surface": s, "area": area})
    qie = pd.DataFrame(q).value_counts().rename("units").reset_index().sort_values(
        ["role", "vehicle", "light", "surface", "area"])
    qie.to_csv(os.path.join(CLEAN, "qie_units_by_condition.csv"), index=False)
    print(f"crashes: {int(flags['crashes'].sum())}, two-vehicle one-at-fault units: {int(qie['units'].sum())}")


if __name__ == "__main__":
    main()
