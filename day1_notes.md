# Day 1 notes (2026-11-28)

## CRIS query (done)
- Tool: TxDOT CRIS Query, Query Builder, query type = Crashes
- Filters: Crash Year 2016-2025 (full years only; 2026 is incomplete), Highway Name = IH0045, Commercial Motor Vehicle Flag = True
- Result: **13,059 crashes** (38,913 units, 36,556 persons). Data as of 11/27/2026.
- Covers all of I-45 (Dallas to Galveston). Filter to the Dallas-Houston corridor in code using County:
  Dallas, Ellis, Navarro, Freestone, Leon, Madison, Walker, Montgomery, Harris.
  Harris is mostly urban Houston and goes south of the corridor too. Decide on day 2 whether to cut Harris at a milepoint or keep it and flag it.
- Export: "Create an Attribute List", 41 crash-level columns, Export CSV. One row per crash.
- Columns pulled: Crash ID, Crash Date/Time/Year, Hour of Day, Day of Week, County, City, Latitude, Longitude,
  Control Section, Control Section Milepoint, Reference Marker Number + Offset, Crash Severity (KABCO),
  Death / Suspected Serious / Non-Suspected Serious / Possible / Total Injury counts, Fatal Crash Flag,
  Manner of Collision, First Harmful Event, Contributing Factors, Light Condition, Weather Condition,
  Surface Condition, Construction Zone Flag, Intersection Related, Road Class, Roadway Part, Roadway Alignment,
  Number of Lanes, Speed Limit, Rural Flag,
  Average Daily Traffic Amount + Year, Adjusted ADT, Adjusted % ADT for Trucks,
  % Single Unit Truck ADT, % Combo Truck ADT.
- **Big find:** every crash record carries the road's traffic volume and truck percentage at that spot.
  Caveat: these only exist where crashes happened, so they can't be the denominator on their own
  (roads with zero crashes would be missing). Use them to cross-check STARS II, not replace it.

## Not pulled yet (optional second export if needed)
Unit-level fields (one row per vehicle): CMV Vehicle Type, CMV Cargo Body Type, Contributing Factor 1-3 per driver,
Autonomous Unit Reported / Autonomous Level Engaged (post Mar 2023). Only needed if we want truck-at-fault splits.

## Still to do
- [ ] Move the CRIS CSV from Downloads into data/raw/ (rename: cris_i45_cmv_2016_2025.csv)
- [ ] STARS II: AADT + truck % for I-45 count stations Dallas to Houston, 2016-2025 (or nearest years)
- [ ] Verify Waabi's NHTSA SGO reports in NHTSA's own CSV
- [ ] Day 2: load CSV in pandas, check nulls and "Unknown" codes, build rates by condition and severity

## Truck miles (denominator) - done at county level
- Source: TxDOT Roadway Inventory feature service (public). I-45 has 4,320 segments.
- Use RDBD_ID = KG (main lanes, both directions). LG/RG repeat the same traffic per side, so adding them double counts.
- County codes: 57 Dallas, 71 Ellis, 82 Freestone, 85 Galveston, 102 Harris, 145 Leon, 154 Madison, 170 Montgomery, 175 Navarro, 236 Walker.
- Saved: data/raw/roadway_i45_mainlanes_by_county_2025.csv
- Full segment-level pull: run `python3 fetch_roadway_inventory.py` on the Mac (needs internet).
- Corridor (9 counties, no Galveston): ~3.76M truck-miles per day on main lanes, about 1.37B per year.

## First rough benchmark (sanity check only, NOT final)
- Corridor main-lane crashes with a commercial vehicle involved, 2016-2025: 9,774 (CRIS Roadway Part = 1 main lane)
- Truck miles, 10 years at 2025 volumes: ~13.7B
- Rate: ~0.71 truck-involved crashes per million truck-miles
- By county: Harris 1.55, Dallas 0.89, Montgomery 0.83, Walker 0.66, Navarro 0.50, Freestone 0.41, Leon 0.34, Madison 0.30, Ellis 0.27
- Severity (main lane, corridor): N 6,988 / C 1,452 / B 859 / A 269 / K 149 / unknown 57
- Known issues to fix on day 2: 2025 volumes applied to all 10 years (use HY_1..HY_9 history);
  "commercial motor vehicle" in CRIS is broader than tractor-trailers; no underreporting correction yet.
- Sideswipes are the most common truck crash type on I-45 (5,384 of 13,059), more than double rear-ends.
