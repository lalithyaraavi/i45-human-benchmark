# I-45 Human Benchmark

**How safe is a human truck driver on I-45 between Dallas and Houston, and what would it take for a driverless truck to show it's safer?**

Built from 10 years of public Texas crash records (13,059 crashes involving a commercial vehicle) and TxDOT traffic counts (12.2 billion truck-miles on the corridor main lanes).

## Key findings

| | Any crash (per M truck-miles) | Serious or fatal (per 100M truck-miles) |
|---|---|---|
| All human truck driving on the corridor | 0.80 | 3.44 |
| Humans in the same conditions as an early AV deployment (daylight, rural) | 0.40 | 1.79 |
| Same conditions, unimpaired truck drivers only | 0.39 | 1.68 |

1. **The benchmark you pick changes the answer.** For a daylight, rural deployment, comparing against all human driving overstates human serious-crash risk by ~90% (95% interval 53-147%). An AV "50% safer than the average trucker" in those conditions would be roughly no safer than the drivers it replaces.
2. **Proving it takes a lot of miles.** Showing a 20% improvement in serious/fatal crashes against the matched benchmark takes ~8 billion driverless miles. Even with zero events, ~170 million miles are needed before "no safer than humans" can be ruled out.
3. **Safest to drive is not fastest to prove.** Rural daylight driving has the lowest human serious-crash rate, so it's the slowest place to build evidence: 8.0B miles vs 2.2B in urban night driving (3.6x).
4. **Night doesn't change how often trucks crash, but makes crashes ~2.5x more likely to be serious or fatal.**
5. **Location drives crash frequency:** urban stretches in Dallas and Houston crash ~3x as often per truck-mile as rural ones.

## App

```
pip install -r requirements.txt
python3 -m streamlit run app/app.py
```

## Reproduce

```
python3 fetch_roadway_inventory.py   # TxDOT Roadway Inventory -> data/raw (needs internet)
python3 src/day2_benchmark.py        # clean crashes, truck-miles by year, rates by severity/county/year
python3 src/day3_segments.py         # ~2-mile sites, site-level model
python3 src/build_unit_flags.py      # needs the CRIS unit export in data/raw (see the script header)
python3 src/day3_conditions.py       # unimpaired benchmark, day/night + wet/dry rates, matched vs naive
python3 src/day4_proof.py            # miles to prove, confidence curves, where to prove first, sensitivity
```

The CRIS crash export is in `data/raw/` with the exact query in `day1_notes.md`.

## Data

- **Crashes:** TxDOT Crash Records Information System (CRIS) public query: I-45, 2016-2025, commercial motor vehicle involved.
- **Truck-miles:** TxDOT Roadway Inventory (main-lane segments, traffic counts by year, truck share).
- **Underreporting:** NHTSA, Blincoe et al. 2023, *The Economic and Societal Impact of Motor Vehicle Crashes, 2019 (Revised)*, DOT HS 813 403.
- **Context:** Waabi's Voluntary Safety Self-Assessment and public posts; NHTSA Standing General Order crash reports. See `sources.md`.

## Methods (short)

- Rates with exact Poisson intervals; location from road segments.
- Day/night and wet/dry exposure from quasi-induced exposure (not-at-fault trucks in two-vehicle crashes), used only within area type.
- Unimpaired benchmark removes crashes where the truck driver had alcohol, drugs, fatigue, medication or illness listed, or a positive test.
- Miles to prove: one-sided exact Poisson test, alpha 0.05, 80% power. Confidence curves: Gamma posterior, Jeffreys prior.

## Limitations

- Truck share of traffic held at the current year for all 10 years; ~40% of 2016-2020 segment counts imputed.
- "Commercial motor vehicle" includes buses and some light trucks (bus-only crashes are 3%).
- Underreporting correction uses national all-vehicle factors.
- The daylight, rural domain is illustrative, not Waabi's actual operating domain.
- Police-reported crashes are not the same as "critical events," which also include conflicts without a collision.

Independent analysis using public data. Not affiliated with Waabi or TxDOT. Any conclusions are my own and not those of the State of Texas or TxDOT.
