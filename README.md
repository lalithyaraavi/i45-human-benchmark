# 🚛 ShadowFleet
### Matched human crash baselines for autonomous trucking

I pulled 10 years of Texas crash records and traffic counts for I-45 between Dallas and Houston to answer one question: **how safe is a human truck driver on that road, and what would it take for a driverless truck to show it's safer?** ShadowFleet builds the human fleet a driverless truck should actually be compared to: human truck drivers on the same roads, in the same conditions.

**[▶ Open the live app](https://shadowfleet-av.streamlit.app)** · [Methods explained](EXPLAINER.md) · [Related work](RELATED_WORK.md)

[![ShadowFleet app](docs/screenshot.png)](https://shadowfleet-av.streamlit.app)

**Contents:** [The problem](#-the-problem) · [Why this matters to Waabi](#-why-this-matters-to-waabi) · [How I did it](#-how-i-did-it) · [What I found](#-what-i-found) · [The app](#-the-app) · [Does it hold up?](#-does-it-hold-up) · [What I learned](#-what-i-learned) · [Next steps](#-next-steps) · [Try it yourself](#-try-it-yourself) · [Limitations](#%EF%B8%8F-limitations)

---

## 🔍 The problem

Waabi's safety goal is for its driverless trucks to be "at least as safe as a licensed and unimpaired human driver." That sounds clear until you try to turn it into a number:

1. Safe compared to **which drivers**? All of them, or only sober, licensed ones?
2. On **which roads**, at **what time of day**? A first deployment usually runs in easy conditions, where humans are already safer than average.
3. Once you have the number, **how many miles** does a driverless fleet need before the comparison means anything?

If you compare against all human driving, the bar looks easier to beat than it really is.

## 💼 Why this matters to Waabi

- 🎯 **A fair target.** The benchmark has to match the operating domain, or "safer than humans" is comparing a daylight highway to everyone, everywhere.
- 📏 **A realistic proof timeline.** Knowing how many miles it takes to show an improvement shapes where and how long a fleet needs to drive.
- 🧪 **Where to focus simulation.** Ranking crash scenarios by how serious they are per mile driven points to what to test first.
- 🧩 **A readiness argument.** The results plug into a safety case, with clear gaps where only Waabi's own fleet and simulation data can fill in.

> On I-45, comparing a daylight, rural deployment to all human driving overstates human serious-crash risk by about **92%**. An AV that's "50% safer than the average trucker" in those conditions would be roughly no safer than the drivers it replaces.

## 🧭 How I did it

| Step | What I did | Data |
|---|---|---|
| 1. Crashes | Every crash on the corridor involving a commercial vehicle, 2016-2025 | TxDOT CRIS (13,059 crashes) |
| 2. Exposure | Truck-miles on the main lanes, by road segment and year | TxDOT Roadway Inventory (12.2B truck-miles) |
| 3. Match the conditions | Day vs night and wet vs dry rates, split within rural and urban stretches | Quasi-induced exposure |
| 4. Remove impairment | Dropped crashes where the truck driver had alcohol, drugs, fatigue, medication or illness listed | CRIS unit records |
| 5. Check exposure independently | Sun position every 10 minutes for 10 years, weighted by hourly truck traffic, plus hourly rain | NOAA, PennDOT |
| 6. Miles to prove | How many driverless miles it takes to show an improvement with 95% confidence and 80% power | Exact Poisson test |
| 7. Hotspots | Which 2-mile stretches are actually riskiest, not just unlucky | Empirical Bayes (Highway Safety Manual) |
| 8. Severity | What makes a crash serious, trained on 2016-2022 and tested on 2023-2025 | Logistic regression vs gradient boosting |
| 9. Second highway | Reran everything on I-10 Houston-San Antonio with the same code | 11,250 crashes, 13.6B truck-miles |

## 📊 What I found

| | Any crash (per M truck-miles) | Serious or fatal (per 100M truck-miles) |
|---|---|---|
| All human truck driving on I-45 | 0.80 | 3.44 |
| Same conditions as an early AV deployment (daylight, rural) | 0.40 | 1.79 |
| Same conditions, unimpaired drivers only | 0.39 | **1.68** |

#### 🎯 1. The benchmark you pick changes the answer
- For a daylight, rural deployment, the naive benchmark overstates human serious-crash risk by about 92% (95% interval 53-147%), and by 111% with measured exposure.
- On I-10, the matched serious benchmark comes out at 1.80 per 100M truck-miles, almost the same as I-45's 1.79.

#### 📏 2. Proving it takes a lot of miles
- Showing a 20% improvement in serious crashes against the matched bar takes about **8.5 billion** driverless miles.
- Even with zero serious crashes, about 178 million miles are needed before "no safer than humans" can be ruled out.
- Rural daylight is the safest place to drive but the slowest place to prove it: 8.0B miles vs 2.2B in urban night driving.

#### 🌙 3. Night and location matter
- Night doesn't change how often trucks crash, but serious crashes are about 3x as common per mile (6.5 vs 2.1 per 100M).
- Urban stretches in Dallas and Houston crash about 3x as often per truck-mile as rural ones. Two Dallas interchanges come out as the top serious-crash sites.

#### 🧪 4. Simulate night rear-ends first
- Rear-end crashes at night rank first on both highways (3.1 per 100M on I-45, 2.5 on I-10).
- Between midnight and 2 am, 23% of rear-end truck crashes on I-45 are serious, vs 7% for rear-ends overall.

#### 🧩 5. What makes a crash serious
- Crash type matters most (sideswipes rarely are serious), then time of day (8-11 pm has 2.4x the odds).
- The model reaches AUC 0.78 on later years it never saw and is well calibrated.

## ✨ The app

The [live app](https://shadowfleet-av.streamlit.app) lets you switch between I-45 and I-10 and between serious and all crashes. It has seven sections:

- 🗺️ **Crash map:** every 2-mile stretch coloured by crash rate.
- 📏 **Proving it:** sliders for miles driven and target improvement, plus a **target checker** where you enter a fleet's miles and crashes and it tells you if the record clears the human bar.
- 🧪 **Safety gaps:** scenario ranking and the severity model.
- 🧩 **Safety case:** a Goal Structuring Notation tree with Waabi's claim at the top, ShadowFleet's results as evidence, and the parts that need Waabi's data marked as open.
- 🔧 **Robustness:** how the result changes when the assumptions do.
- 📝 **Notes:** what went wrong, what I'd do next, and sources.

Every section has its own link, for example [`?section=safety-case`](https://shadowfleet-av.streamlit.app/?section=safety-case).

## ✅ Does it hold up?

- **Exposure checks agree.** Day/night and wet/dry splits estimated from crash data match an independent measurement from sun position and NOAA rain within 4 and 2 points.
- **Hotspot ranking predicts the future.** Empirical Bayes cuts the error predicting later serious crashes by 20% vs raw rates.
- **Same code, second highway.** I-10 gives a matched benchmark within 0.01 of I-45.
- **Numbers checked twice.** Every key number is recomputed in SQL (DuckDB) and compared to the pandas result. 16 tests run on every push.

## 🧠 What I learned

- **Location has to come from road counts.** My first day/night split came from crash data alone and flattened the rural vs urban gap (0.76 vs 0.84 when road counts said 0.39 vs about 1.1). Now the crash-based method is only used for day vs night within each area.
- **Public data is messy.** TxDOT's export has eleven lines of disclaimer above the header, and some latitudes just say "No Data".
- **Not every weather station is usable.** Three small airports along I-10 only report rain when it rains, so they can't give a share of wet hours.
- **Safest isn't fastest to prove.** The conditions a company would deploy in first are the ones that take the most miles to build evidence.

## 🔮 Next steps

- Carry the benchmark's own uncertainty into the target checker instead of treating it as known.
- Swap the Pennsylvania hourly truck profile for Texas counts.
- Match on more of the operating domain: weather, traffic density, work zones.
- Add near-misses. Police reports only see crashes, while Waabi's critical events include conflicts that never became one.

## 🚀 Try it yourself

#### Run the app
```bash
pip install -r requirements.txt
python3 -m streamlit run app/app.py
```

#### Rerun the analysis
```bash
pip install -r requirements.txt pytest
python3 run_all.py                 # whole pipeline, about 30 s
python3 -m pytest -q               # 16 checks
CORRIDOR=i10 python3 run_all.py    # same pipeline on I-10 -> outputs/i10
```

Corridor settings (highway, counties, weather stations) live in `src/corridor.py`. The exact CRIS query is in `day1_notes.md`.

<details>
<summary>Pipeline steps</summary>

| Script | What it does |
|---|---|
| `fetch_roadway_inventory.py` | TxDOT Roadway Inventory -> data/raw (needs internet) |
| `src/day2_benchmark.py` | clean crashes, truck-miles by year, rates by severity/county/year |
| `src/day3_segments.py` | about 2-mile sites, site-level model |
| `src/build_unit_flags.py` | impairment and fault flags from the CRIS unit export |
| `src/day3_conditions.py` | unimpaired benchmark, day/night and wet/dry rates, matched vs naive |
| `src/day4_proof.py` | miles to prove, confidence curves, where to prove first, sensitivity |
| `src/measured_exposure.py` | sun position, hourly truck profile and NOAA rain to check the exposure estimates |
| `src/hotspots_eb.py` | negative binomial safety model, Empirical Bayes ranking, out-of-time validation |
| `src/model_severity.py` | serious crash model, time split, calibration, feature importance |
| `src/scenarios.py` | crash type x light x surface, ranked by serious crashes per truck-mile |
| `src/run_sql.py` | runs `sql/*.sql` with DuckDB and checks every number against pandas |
| `src/safety_case.py` | safety-case tree built from the current numbers |
| `src/compare_corridors.py` | I-45 vs I-10 side by side |
| `src/target_check.py` | checks an AV fleet's crash record against a human target |

</details>

## ⚠️ Limitations

- Truck share of traffic is held at the current year for all 10 years, and about 40% of 2016-2020 segment counts are imputed.
- "Commercial motor vehicle" includes buses and some light trucks (bus-only crashes are 3%).
- The underreporting correction uses national all-vehicle factors, and the hourly truck profile is from Pennsylvania.
- The daylight, rural domain is illustrative, not Waabi's actual operating domain.
- Police-reported crashes aren't the same as critical events, which also include conflicts without a collision.

**Built by [Lalithya Raavi](https://linkedin.com/in/lalithyaraavi), Systems Design Engineering at the University of Waterloo, for Waabi's Safety Methodologies team.**

## 📚 Data sources

1. TxDOT Crash Records Information System (CRIS), public query: I-45 and I-10, 2016-2025, commercial motor vehicle involved.
2. TxDOT Roadway Inventory: main-lane segments, traffic counts by year, truck share.
3. NOAA Local Climatological Data: hourly precipitation at 5 airports along each corridor.
4. PennDOT 2023 traffic data: interstate truck hourly profile (Table 360).
5. NHTSA, Blincoe et al. 2023, *The Economic and Societal Impact of Motor Vehicle Crashes, 2019 (Revised)*, DOT HS 813 403.
6. Waabi's Voluntary Safety Self-Assessment and public posts. More in `sources.md`.

*Independent analysis using public data. Not affiliated with or endorsed by Waabi or TxDOT. Any conclusions are my own and not those of the State of Texas or TxDOT.*
