# Day 2 notes (2026-11-28)

Script: `python3 src/day2_benchmark.py` (reruns everything from data/raw).
Outputs: data/clean/crashes_clean.csv, data/clean/exposure_county_year.csv, outputs/benchmark_*.csv, outputs/crash_mix_by_condition.csv

## Data pipeline
- Crashes: 13,059 raw -> 12,431 in the 9 corridor counties (Galveston dropped) -> **9,774 on main lanes** (frontage roads and ramps dropped to match main-lane truck miles)
- Truck miles: main-lane segments (RDBD_ID = KG) x year-specific traffic counts (HY_1..HY_9) x truck share
  - 2016-2020: ~40% of segment counts imputed with the county median growth ratio. 2021+: under 4%.
  - Truck share is the current year's, held constant (limitation).
- Total: **12.16 billion truck-miles** on the corridor main lanes, 2016-2025

## Headline benchmark (human-driven, I-45 Dallas-Houston main lanes)
| Tier | Crashes | Rate per million truck-miles (95% CI) | After underreporting correction |
|---|---|---|---|
| Any crash | 9,774 | 0.80 (0.79-0.82) | 1.76 |
| Property damage only | 7,029 | 0.58 | 1.44 |
| Injury (A/B/C) | 2,595 | 0.21 | 0.31 |
| Serious or fatal (K/A) | 418 | 0.034 (3.4 per 100M) | 0.034 |
| Fatal | 150 | 0.012 (1.2 per 100M) | 0.012 |

Underreporting factors: NHTSA, Blincoe et al. 2023 (DOT HS 813 403), Table 1-3: 59.7% of PDO crashes and 31.9% of injury crashes unreported nationally; fatal crashes assumed fully reported. These are national, all-vehicle numbers. Truck crashes are probably reported more often (more damage), so the corrected rate is likely an upper bound. Use it as a range in the sensitivity chart.

## Findings worth keeping
1. **Location changes the benchmark ~5x.** Any-crash rate: Harris 1.60, Dallas 1.02, Montgomery 0.94 vs Madison 0.32, Ellis 0.33, Leon 0.39. Serious/fatal rates are much flatter (2.1-6.3 per 100M). Urban congestion drives fender-benders, not deaths.
2. **Night crashes are ~3x more likely to be serious.** 30% of crashes happen in the dark, and 7.8% of those are serious/fatal vs 2.7% in daylight.
3. **Most common is not most dangerous.** Sideswipes are 47% of truck crashes but only 1.4% are serious/fatal. Rear-ends (6.9%) and single-vehicle crashes (7.5%) are far more severe. A benchmark that counts all crashes equally would point a safety team at the wrong problem.
4. **Rural crashes are more severe** (5.4% serious/fatal vs 3.3% urban), even though urban counties crash more often.
5. Rate is fairly stable year to year (0.67-0.88), drifting down since 2021.

## Waabi's NHTSA reports
2 reports, both Aug 2026, both on this corridor (Hutchins, Dallas Co.; Fairfield, Freestone Co.). See waabi_nhtsa_sgo_reports.md.

## Day 3 next
- Exposure by condition (day vs night, rain vs dry) so condition rates are real rates, not just crash shares. Plan: hourly truck volume profile from TxDOT permanent count stations + sunrise/sunset, and weather hours from NOAA. Fallback: quasi-induced exposure.
- Regression (negative binomial) of crash counts by segment with traffic, lanes, speed limit, rural/urban.
- The bias finding: naive benchmark vs condition-matched benchmark (the "A/B test of two benchmark models").
