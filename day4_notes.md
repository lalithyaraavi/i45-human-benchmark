# Day 4 notes (2026-11-28)

Script: `python3 src/day4_proof.py`. App: `python3 -m streamlit run app/app.py`.

## Miles to prove (one-sided exact Poisson, alpha 0.05, 80% power)

| Benchmark | Outcome | 10% safer | 20% safer | 50% safer | Zero-event miles |
|---|---|---|---|---|---|
| Naive (all corridor driving) | any crash | 752M | 179M | 24M | 3.7M |
| Naive | serious/fatal | 17.4B | 4.2B | 567M | 87M |
| Matched (daylight, rural) | any crash | 1.49B | 358M | 49M | 7.5M |
| Matched | serious/fatal | 33.1B | 8.0B | 1.09B | 167M |
| Matched + unimpaired | serious/fatal | 35.6B | 8.5B | 1.16B | 178M |

At 100 trucks x 100k miles a year (10M miles/yr): ~850 years to show 20% safer on serious/fatal crashes against Waabi's own bar; ~18 years even with zero events.

## False confidence from the naive benchmark
If the AV is truly only as safe as matched humans:
- judged against matched humans, confidence stays near 50% forever (correct: it isn't safer)
- judged against all human driving: 94% "confident it's safer" after 10M miles (any crash), ~100% after 100M; for serious/fatal, 81% after 100M and 99.9% after 1B

## Where to prove it first (20% improvement, serious/fatal)
| Cell | Human rate per 100M | Share of truck-miles | Miles to prove |
|---|---|---|---|
| Urban, dark/twilight | 6.5 | 16% | 2.2B |
| Rural, dark/twilight | 3.9 | 19% | 3.7B |
| Urban, daylight | 2.3 | 33% | 6.4B |
| Rural, daylight | 1.8 | 32% | 8.0B |

Any crash: urban daylight 130M vs rural night 395M. Different ranking from serious/fatal because urban crashes are frequent but mostly minor.

## Illustrative ~48k miles (from "nearly 200 trips", ~240 mi each; an estimate, not a Waabi figure)
- Expected matched-human serious/fatal events in 48k miles: 0.0009. Humans would also have zero 99.9% of the time.
- Expected any-crash events: 0.019 (humans also zero 98% of the time).
- 48k miles = 0.6% of the zero-event miles needed for an any-crash claim, 0.03% for serious/fatal.
- Framing for the memo: this is why simulation carries the safety case early, which is Waabi's own stated approach.

## Sensitivity (matched benchmark)
- Serious/fatal (base 1.79 per 100M): truck share +/-20% -> 1.50-2.24; statistical 95% -> 1.41-2.18; unimpaired -> 1.68; bus-only excluded -> 1.75; imputation +/-10% -> 1.77-1.83.
- Any crash (base 0.40 per M): underreporting correction -> 0.87 (biggest swing); truck share -> 0.33-0.50.
- The headline (matched is about half of naive) holds in every row, as long as both benchmarks use the same assumption.

## App sections
1. Benchmark comparison (naive / matched / matched + unimpaired)
2. Map of ~2-mile sites, colored by rate
3. Miles and years to prove, with sliders (improvement, fleet size, miles per truck)
4. Confidence curves: false confidence from the wrong benchmark
5. Safest to drive vs fastest to prove
6. What early operating miles can and can't show
7. Sensitivity tornado
8. Methods and limitations

## Next (day 5)
- Deploy on Streamlit Community Cloud and check the map renders.
- 1-page memo in Waabi's terms.
- Portfolio page and the two emails.
