# ShadowFleet

*Matched human crash baselines for autonomous trucking.*

**[Open the live app](https://shadowfleet-av.streamlit.app)** · [Methods explained](EXPLAINER.md) · [Related work](RELATED_WORK.md)

[![ShadowFleet app](docs/screenshot.png)](https://shadowfleet-av.streamlit.app)

ShadowFleet builds the human fleet a driverless truck should be compared to: human truck drivers on the same roads, in the same conditions.

Built by [Lalithya Raavi](https://linkedin.com/in/lalithyaraavi) (Systems Design Engineering, University of Waterloo) for Waabi's Safety Methodologies team. Independent project using public data; not affiliated with or endorsed by Waabi or TxDOT.

**How safe is a human truck driver on I-45 between Dallas and Houston, and what would it take for a driverless truck to show it's safer?**

Built from 10 years of public Texas crash records (13,059 crashes involving a commercial vehicle) and TxDOT traffic counts (12.2 billion truck-miles on the corridor main lanes).

## Key findings

| | Any crash (per M truck-miles) | Serious or fatal (per 100M truck-miles) |
|---|---|---|
| All human truck driving on the corridor | 0.80 | 3.44 |
| Humans in the same conditions as an early AV deployment (daylight, rural) | 0.40 | 1.79 |
| Same conditions, unimpaired truck drivers only | 0.39 | 1.68 |

1. **The benchmark you pick changes the answer.** For a daylight, rural deployment, comparing against all human driving overstates human serious-crash risk by ~90% (95% interval 53-147%), and by 111% with measured exposure. An AV "50% safer than the average trucker" in those conditions would be roughly no safer than the drivers it replaces.
2. **Proving it takes a lot of miles.** Showing a 20% improvement in serious/fatal crashes against the matched benchmark takes ~8 billion driverless miles. Even with zero events, ~170 million miles are needed before "no safer than humans" can be ruled out.
3. **Safest to drive is not fastest to prove.** Rural daylight driving has the lowest human serious-crash rate, so it's the slowest place to build evidence: 8.0B miles vs 2.2B in urban night driving (3.6x).
4. **Night doesn't change how often trucks crash, but serious or fatal crashes are ~3x as common per mile** (6.5 vs 2.1 per 100M, measured exposure).
5. **Location drives crash frequency:** urban stretches in Dallas and Houston crash ~3x as often per truck-mile as rural ones. Empirical Bayes ranking points to two Dallas interchanges (sections 0092-02 and 0092-14) as the top serious-crash sites, and cuts the error predicting later serious crashes by 20% vs raw rates.
6. **What makes a crash serious:** crash type first (sideswipes rarely are), then time of day (8-11 pm has 2.4x the odds). A logistic model tested on later years reaches AUC 0.78 and is well calibrated.
7. **The exposure estimates hold up.** Day/night and wet/dry splits estimated from crash data (quasi-induced exposure) match an independent measurement from sun position and NOAA hourly rain within 4 and 2 points.
8. **It holds on a second highway.** Rerun with the same code on I-10 Houston-San Antonio (11,250 crashes, 13.6B truck-miles), the matched serious/fatal benchmark is 1.80 vs 1.79 per 100M on I-45, and the naive benchmark overstates human risk by 77% (95% interval 41-128%). Details in [corridor_i10_notes.md](corridor_i10_notes.md).
9. **Simulate night rear-ends first.** Ranked by serious crashes per truck-mile driven in each condition, rear-end crashes at night come first on both highways (3.1 per 100M on I-45, 2.5 on I-10) and are about a fifth of all serious crashes. Between midnight and 2 am, 23% of rear-end truck crashes on I-45 are serious, vs 7% for rear-ends overall.

The app also has a **safety-case tab**: a Goal Structuring Notation tree with Waabi's "at least as safe as a licensed and unimpaired human driver" claim at the top, ShadowFleet's results as the evidence, and the parts that need Waabi's own fleet and simulation data marked as open. And a **target checker**: enter an AV fleet's miles and crashes and it says whether the record clears the matched human bar at 95% confidence, and how many more miles it needs if not. How this builds on RAND's and Waymo's published work: [RELATED_WORK.md](RELATED_WORK.md).

Every method is explained in plain English with a worked example in [EXPLAINER.md](EXPLAINER.md).

## App

```
pip install -r requirements.txt
python3 -m streamlit run app/app.py
```

## Reproduce

```
pip install -r requirements.txt pytest
python3 run_all.py      # whole pipeline, ~30 s (roadway fetch skipped if the file exists)
python3 -m pytest -q    # 16 checks: counts, rates, math, models, SQL vs pandas, second corridor

CORRIDOR=i10 python3 run_all.py   # same pipeline on I-10 Houston-San Antonio -> outputs/i10
```

Corridor settings (highway, counties, weather stations) live in `src/corridor.py`.

Tests run on every push (GitHub Actions). Pipeline steps, in order:

| Script | What it does |
|---|---|
| `fetch_roadway_inventory.py` | TxDOT Roadway Inventory -> data/raw (needs internet) |
| `src/day2_benchmark.py` | clean crashes, truck-miles by year, rates by severity/county/year |
| `src/day3_segments.py` | ~2-mile sites, site-level model |
| `src/build_unit_flags.py` | impairment and fault flags from the CRIS unit export (see script header) |
| `src/day3_conditions.py` | unimpaired benchmark, day/night + wet/dry rates, matched vs naive |
| `src/day4_proof.py` | miles to prove, confidence curves, where to prove first, sensitivity |
| `src/measured_exposure.py` | sun position + hourly truck profile + NOAA rain, checks the exposure estimates |
| `src/hotspots_eb.py` | negative binomial safety model, Empirical Bayes site ranking, out-of-time validation |
| `src/model_severity.py` | serious/fatal crash model, time split, calibration, feature importance |
| `src/scenarios.py` | crash type x light x surface, ranked by serious crashes per truck-mile in that condition |
| `src/run_sql.py` | runs `sql/*.sql` with DuckDB and checks every number against the pandas results |
| `src/safety_case.py` | safety-case argument (GSN) built from the current numbers -> outputs/safety_case.dot |
| `src/compare_corridors.py` | I-45 vs I-10 side by side -> outputs/corridor_comparison.csv |
| `src/target_check.py` | (library + CLI) checks an AV fleet's crash record against a human target |

The CRIS crash export is in `data/raw/` with the exact query in `day1_notes.md`.

## Data

- **Crashes:** TxDOT Crash Records Information System (CRIS) public query: I-45 (and I-10 for the second corridor), 2016-2025, commercial motor vehicle involved.
- **Truck-miles:** TxDOT Roadway Inventory (main-lane segments, traffic counts by year, truck share).
- **Weather:** NOAA Local Climatological Data, hourly precipitation at 5 airports along each corridor.
- **Truck timing:** PennDOT 2023 traffic data, interstate truck hourly profile (Table 360).
- **Underreporting:** NHTSA, Blincoe et al. 2023, *The Economic and Societal Impact of Motor Vehicle Crashes, 2019 (Revised)*, DOT HS 813 403.
- **Context:** Waabi's Voluntary Safety Self-Assessment and public posts; NHTSA Standing General Order crash reports. See `sources.md`.

## Methods (short)

- Rates with exact Poisson intervals; location from road segments.
- Day/night and wet/dry exposure from quasi-induced exposure (not-at-fault trucks in two-vehicle crashes), used only within area type.
- Unimpaired benchmark removes crashes where the truck driver had alcohol, drugs, fatigue, medication or illness listed, or a positive test.
- Measured exposure check: sun elevation every 10 minutes for 10 years (NOAA solar equations), weighted by hourly truck volume; wet roads from NOAA hourly rain.
- Hotspots: negative binomial safety performance function with truck-miles offset, Empirical Bayes estimates (Highway Safety Manual), validated on later years.
- Severity: logistic regression vs gradient boosting, trained 2016-2022, tested 2023-2025.
- Miles to prove: one-sided exact Poisson test, alpha 0.05, 80% power. Confidence curves: Gamma posterior, Jeffreys prior.

## Limitations

- Truck share of traffic held at the current year for all 10 years; ~40% of 2016-2020 segment counts imputed.
- "Commercial motor vehicle" includes buses and some light trucks (bus-only crashes are 3%).
- Underreporting correction uses national all-vehicle factors.
- Hourly truck profile is from Pennsylvania interstates, not Texas (flat profile shown as a sensitivity case).
- The daylight, rural domain is illustrative, not Waabi's actual operating domain.
- Police-reported crashes are not the same as "critical events," which also include conflicts without a collision.

Independent analysis using public data. Not affiliated with Waabi or TxDOT. Any conclusions are my own and not those of the State of Texas or TxDOT.
