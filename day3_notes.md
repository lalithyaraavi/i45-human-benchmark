# Day 3 notes (2026-11-28)

Scripts (run in order after day 2):
1. `python3 src/day3_segments.py`: ~2-mile sites, crash counts, negative binomial model
2. `python3 src/build_unit_flags.py`: unit-level summaries (needs data/raw/cris_i45_units_2016_2025.csv)
3. `python3 src/day3_conditions.py`: unimpaired benchmark, condition rates, bias finding

## Headline: the fair benchmark is about half the naive one

Waabi's stated bar is to be "at least as safe as a licensed and unimpaired human driver" in the same operating domain (Voluntary Safety Self-Assessment, sec. 3.1). Illustrative first driverless domain: **daylight, rural I-45**.

| Benchmark | Any crash (per M truck-miles) | Serious or fatal (per 100M truck-miles) |
|---|---|---|
| A. Naive: all human truck driving on the corridor | 0.80 | 3.44 |
| B. Matched: daylight, rural road segments | 0.40 (0.38-0.42) | 1.79 (1.41-2.18) |
| B + unimpaired truck drivers only | 0.39 | 1.68 |

- The naive benchmark overstates human crash risk in that domain by **~100%** (any crash, 95% interval 89-114%) and **~90%** for serious/fatal crashes (53-147%). With the unimpaired adjustment, the naive number is about **2x** the fair one.
- What it means: an AV that is "50% safer than the average human trucker" on serious crashes, but only drives daytime rural miles, would be roughly **no safer** than the humans it actually replaces.

## Unimpaired benchmark (Waabi's own bar)
| | Crashes | Per M truck-miles | Serious/fatal per 100M | Fatal per 100M |
|---|---|---|---|---|
| All human truck drivers | 9,774 | 0.80 | 3.44 | 1.23 |
| Unimpaired truck drivers (truck driver impairment removed) | 9,562 | 0.79 | 3.23 (-6%) | 1.11 (-9%) |
| No impaired driver involved at all | 9,205 | 0.76 | 2.65 (-23%) | 0.77 (-38%) |

Only crashes where the *truck* driver was impaired are removed for Waabi's bar. Crashes caused by other impaired drivers stay in, because an AV still meets those drivers on the road. Impairment = alcohol, drugs, fatigue/asleep, medication, illness (contributing factors), or a positive test.

Who had a contributing factor: truck driver 46.7%, only the other driver 40.1%, nobody listed 13.2%. So roughly half of truck-involved crashes start with the other vehicle.

## Location (measured directly)
119 sites of ~2 miles, 259 main-lane miles, 95% of crashes matched to a site.

| Area (TxDOT code) | Truck-miles (M) | Crashes | Per M | Serious/fatal per 100M |
|---|---|---|---|---|
| Large urbanized | 4,992 | 5,818 | 1.17 | 3.93 |
| Rural | 6,116 | 2,359 | 0.39 | 2.57 |
| Small urban | 919 | 496 | 0.54 | 2.07 |

- Urban sections crash 3x as often per truck-mile. Hotspots: I-45 in Dallas (0092-14, mp 8-9: 3.7 per M) and Houston (0500-03: four 2-mile sites between mp 16 and 30 at 3.1-3.5 per M, vs 0.3-1.9 elsewhere on that section).
- Negative binomial model (offset = truck-miles; traffic per lane, truck %, urban, 75 mph): coefficients have wide intervals with only 119 sites and correlated road features. Only reliable term: 75 mph sections have fewer serious/fatal crashes per mile (rate ratio 0.48, 0.25-0.90), almost certainly because 75 mph sections are open rural road without interchanges, not because speed is safer. Present the area comparison, not the model coefficients.

## Day vs night, wet vs dry (quasi-induced exposure)
Truck-miles by condition aren't published, so the split comes from where *not-at-fault* trucks were in two-vehicle crashes with one driver at fault (3,609 trucks). Estimated: 34% of truck-miles in dark/twilight, 17% on wet roads.

| | Share of truck-miles | Any crash per M | Serious/fatal per 100M |
|---|---|---|---|
| Daylight | 66% | 0.83 | 2.28 |
| Dark / twilight | 34% | 0.76 | 5.68 |
| Dry | 83% | 0.81 | 3.74 |
| Wet | 17% | 0.76 | 2.03 |

- **Night doesn't change how often trucks crash, but it makes crashes 2.5x more likely to be serious or fatal.**
- Wet roads look *safer* for serious crashes. Likely explanation: people slow down in rain. Worth one line in the memo, not a headline.
- Limitation: this method flattens differences in crash frequency between busy and quiet roads (not-at-fault involvement also rises with traffic), so it is only used for light and surface, never for location.

## Known limitations (for the memo)
- Truck share of traffic held at the current year's value for all 10 years.
- 2016-2020 traffic counts imputed for ~40% of segments.
- CRIS "commercial motor vehicle" includes buses and some light trucks; bus-only crashes are 3.0% of the total (294).
- Underreporting correction uses national all-vehicle factors (upper bound for trucks).
- Rural/urban: TxDOT roadway code for location; CRIS crash "Rural Flag" (a different definition) only inside the light/surface split.

## Next (day 4)
- Confidence curve: how many driverless miles to show the AV beats benchmark B, for any crash and serious/fatal.
- "Where to prove it first": miles needed by area x light, safest-to-drive vs fastest-to-prove.
- Sensitivity chart: truck share +/-20%, imputation, underreporting factors, exposure split.
- Streamlit app: I-45 map of the 119 sites, sliders.
