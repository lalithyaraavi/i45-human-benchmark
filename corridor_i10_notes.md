# Second corridor: I-10 Houston-San Antonio (2026-11-28)

Does the method work on a road it wasn't built on? Same pipeline, new highway.

```
CORRIDOR=i10 python3 run_all.py      # writes data/clean/i10 and outputs/i10
python3 src/compare_corridors.py     # outputs/corridor_comparison.csv
```

## Data pulled
- **CRIS:** Crash Year 2016-2025, Highway Name = IH0010, Commercial Motor Vehicle Flag = True. 27,429 crashes statewide (83,131 units). Same 41 crash columns as I-45, plus the unit export with the same 23 columns. Kept the 10 corridor counties: 14,196 crashes, 43,028 units. Data as of 11/28/2026.
- **Roadway Inventory:** HWY = IH0010, main lanes (KG) in the corridor counties, 769 segments.
- **NOAA hourly rain:** Houston IAH (already pulled), Houston Sugar Land, Austin Bergstrom, New Braunfels, San Antonio Intl. Same method as I-45; recomputing Dallas Love Field 2016 with the new code matched the old file exactly (0.0813 / 0.1245).
  - La Grange, Gonzales and Giddings airports only file a precipitation value when it rains, and San Marcos has long gaps, so none of them can give a share of hours. Mid-corridor counties use the nearest airport that reports every hour.

## Corridor
East to west: Harris, Fort Bend, Waller, Austin, Colorado, Fayette, Gonzales, Caldwell, Guadalupe, Bexar. Harris and Bexar are kept whole, as Harris is for I-45. 10,555 crashes fall on corridor main-lane segments.

## Results side by side

| | I-45 Dallas-Houston | I-10 Houston-San Antonio |
|---|---|---|
| Truck-involved crashes, main lanes | 9,774 | 11,250 |
| Truck-miles | 12.2B | 13.6B |
| Naive benchmark, any crash per M | 0.80 | 0.83 |
| Naive benchmark, serious/fatal per 100M | 3.44 | 3.18 |
| Rural / urban crash rate per M | 0.39 / 1.07 | 0.30 / 1.15 |
| **Matched (daylight, rural), serious/fatal per 100M** | **1.79** | **1.80** |
| Naive overstates serious/fatal risk by | 92% (53-147%) | 77% (41-128%) |
| Same, with measured exposure | 111% | 84% |
| Unimpaired drivers, change in serious/fatal rate | -6% | -6% |
| Daylight share, measured vs QIE | 70% vs 66% | 70% vs 69% |
| Wet-road share, measured vs QIE | 15% vs 17% | 15% vs 17% |
| Night vs day serious/fatal rate | 3.0x | 2.1x |
| Miles to prove 20% safer (matched + unimpaired) | ~8.5B | ~8.5B |
| Zero-event miles | 178M | 177M |
| Miles to prove: rural daylight vs urban dark | 8.0B vs 2.2B | 8.0B vs 3.0B |
| Severity model AUC (tested on 2023-2025) | 0.78 | 0.75 |
| EB vs raw, error predicting later serious crashes | 1.23 vs 1.54 | 1.24 vs 1.51 |

## What held and what didn't
- **Held:** the naive benchmark overstates human serious-crash risk on both roads, with intervals well above zero. The matched benchmark is almost identical (1.79 vs 1.80), so ~8.5B miles to prove 20% safer is not an I-45 quirk.
- **Held:** QIE matches measured exposure on I-10 too, even closer for daylight (69% vs 70%).
- **Held:** Empirical Bayes beats raw rates at predicting later serious crashes (18% lower error), and the severity model still ranks crashes well on later years.
- **Weaker:** night is 2.1x worse for serious crashes on I-10 vs 3.0x on I-45, so "where to prove first" still favours urban night driving, but by 2.7x instead of 3.6x.
- **Different:** rural I-10 has fewer crashes per truck-mile than rural I-45 (0.30 vs 0.39). Rural serious/fatal rates are close (2.44 vs 2.57 per 100M), and with a smaller night penalty on I-10 the daylight discount is smaller too (0.74 vs 0.70), so the matched serious/fatal rate ends up the same.
- Miles to prove are found on a grid with 0.6% steps, so the two ~8.5B values landing on the same grid point is rounding, not an error.

## Top I-10 serious/fatal sites (Empirical Bayes)
Austin County near Sealy (0271-02), Waller County near Brookshire (0271-04), and east Harris near Channelview (0508-01). The first two are where I-10 changes from rural to the Houston suburbs.
