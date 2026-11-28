# Upgrade notes (2026-11-28)

Everything runs with `python3 run_all.py`; checks with `python3 -m pytest -q` (11 tests, also on every push).

## 1. Measured exposure (`src/measured_exposure.py`)
Independent check on the day 3 exposure estimates, which came from not-at-fault trucks in crashes (QIE).

| | Measured | QIE estimate |
|---|---|---|
| Daylight share of truck-miles | 69.9% (sun position x PennDOT interstate truck profile) | 65.7% |
| Daylight share, flat 24-hour profile | 50.7% (sensitivity) | |
| Wet-road share | 15.1% (NOAA rain this hour or 2 before) | 17.1% |
| Rain-hour share | 10.1% (lower bound) | |

- Sun elevation every 10 minutes, 2016-2025, at each county's center, Central time. Daylight = above -0.833 deg.
- NOAA LCD hourly precipitation: Dallas Love Field, Corsicana, College Station, Conroe, Houston IAH. Each county uses its nearest station.
- Night serious/fatal rate with measured exposure: 6.49 vs 2.14 per 100M (3.0x; QIE gave 2.5x).
- Matched benchmark with measured daylight: 0.36 any crash per M, 1.63 serious/fatal per 100M. Naive overstates by 122% and 111% (QIE: 101% and 92%). Finding gets stronger.

## 2. Empirical Bayes hotspots (`src/hotspots_eb.py`)
- 119 sites (~2 miles each). Negative binomial: crashes ~ area + log(traffic per lane), offset log(truck-miles).
- Overdispersion: alpha 0.38 (any crash), 0.16 (serious/fatal). Weight on the model for serious/fatal is 0.55-0.9, so EB matters a lot there and little for all crashes.
- Out-of-time test (rank on 2016-2020, check on 2021-2025):

| Outcome | Method | Error predicting later counts | Later crashes at top-15 sites |
|---|---|---|---|
| any crash | raw | 9.99 | 1,228 |
| any crash | EB | 9.46 | 1,322 |
| serious/fatal | raw | 1.54 | 32 |
| serious/fatal | EB | 1.23 | 36 |
| serious/fatal | model only | 1.22 | 32 |

- Serious crashes per site are rare, so rankings are noisy for every method (rank correlation with later years 0.03 raw, 0.11 EB). EB mainly avoids chasing one-off clusters.
- Top serious/fatal sites: Dallas 0092-02 (EB 8.2 vs model 4.6), Dallas 0092-14 (two sites).

## 3. Severity model (`src/model_severity.py`)
- Outcome: serious or fatal, given a crash. Train 2016-2022 (6,833), test 2023-2025 (2,884). Test base rate 4.2%.

| Model | AUC | Avg precision | Brier |
|---|---|---|---|
| base rate | 0.50 | 0.042 | 0.040 |
| logistic regression | 0.776 | 0.122 | 0.038 |
| gradient boosting | 0.761 | 0.120 | 0.039 |

- Logistic wins and is well calibrated.
- Permutation importance: crash type >> time of day > speed limit > surface.
- Odds ratios: sideswipe 0.28 (vs angle), wet road 0.50, 8-11 pm 2.38 and midnight-5 am 1.90 (vs 4-7 pm), weekend 1.36, +1 SD speed limit 1.50.

## 4. Pipeline
- `run_all.py` runs every step in order (~30 s).
- `tests/test_pipeline.py`: crash count, truck-miles, headline rates, matched < naive, QIE vs measured, miles-to-prove math, solar elevation at a known time, EB between model and observed, severity AUC > 0.7.
- GitHub Actions runs both on every push.

# Round 2 (2026-11-28): matching the job posting

| Posting asks for | Added |
|---|---|
| Identify safety gaps | `src/scenarios.py` + app section 8: crash type x light x surface ranked by serious crashes per truck-mile in that condition. Night rear-ends first on both highways. |
| Verify against safety targets | `src/target_check.py` + app section 4: exact Poisson check of an AV fleet's record against the matched bar, with miles still needed. |
| Research on methods, standards, human benchmarks | `RELATED_WORK.md` + app expander: Waabi VSSA, RAND, Waymo benchmark papers, UL 4600, ISO 21448, HSM Empirical Bayes, QIE. |
| SQL / data mining tools | `sql/*.sql` run with DuckDB (`src/run_sql.py`), checked against pandas in the tests. |
| Dashboards | Highway switch at the top of the app: every number, chart and the map follow I-45 or I-10. |

- Rear-end, dark, dry: 3.1 serious per 100M truck-miles in that condition (I-45), 2.5 (I-10); 23% and 20% of all serious crashes.
- Rear-ends midnight to 2 am: 23% serious, vs 7% for all rear-ends.
- Target checker agrees with the rule of three: 0 events needs 3.0 / rate miles (178M against Waabi's bar).
