# Related work

Where ShadowFleet sits next to published work on AV safety benchmarks, and what it borrows or does differently.

## The target: Waabi's own safety claims
**Waabi, *A Scalable Approach to Safety*, Voluntary Safety Self-Assessment v1.1 (Nov 2023).**
Waabi's VSSA says it strives to be "at least as safe as a licensed and unimpaired human driver" in the same operational design domain, using the same base vehicle. It also says Waabi sets acceptance criteria for deployment readiness and defines targets for them based on the exposure it intends to sign off.
- *ShadowFleet:* turns that sentence into a number for a public Texas corridor. "Licensed and unimpaired" becomes the unimpaired benchmark (section 4 of EXPLAINER.md). "Same ODD" becomes the matched benchmark. "Exposure it intends to sign off" is what the miles-to-prove calculator and the target checker work with.

## How many miles it takes
**Kalra, N. and Paddock, S. M. (2016). *Driving to Safety: How Many Miles of Driving Would It Take to Demonstrate Autonomous Vehicle Reliability?* RAND RR-1478; also *Transportation Research Part A* 94, 182-193.**
The standard reference for the statistics of proving AV safety by driving. It concludes that AVs would need hundreds of millions to hundreds of billions of miles, and that developers "cannot drive their way to safety."
- *ShadowFleet:* uses the same kind of calculation (rare events, Poisson counts) but with a benchmark matched to an operating domain and a truck corridor, not a national passenger-car fatality rate. It adds statistical power (80%), confidence curves, and the point that the choice of benchmark changes the answer as much as the miles do. The ~8.5B-mile result is in the same range as RAND's figures, though the setups differ, so the numbers aren't directly comparable.

## Building a human benchmark from police-reported crashes
**Scanlon, J. M., Kusano, K. D., Fraade-Blanar, L. A., McMurry, T. L., Chen, Y.-H., and Victor, T. (2024). Benchmarks for retrospective automated driving system crash rate analysis using police-reported crash data. *Traffic Injury Prevention.* arXiv:2312.13228.**
Waymo's method for human crash-rate benchmarks from public police-reported data. It covers data selection, underreporting and reporting thresholds, choosing the driver and vehicle population to compare against, and severity levels, and warns that researchers should be cautious when picking a benchmark.
- *ShadowFleet:* follows the same steps (public data, underreporting correction from Blincoe et al. 2023, severity levels, matching the population) for heavy trucks on a freight corridor instead of passenger cars in cities. It adds matching on light conditions and road type within the corridor, and checks the light and wet-road exposure split against a direct measurement.

**Kusano, K. D., Scanlon, J. M., Chen, Y.-H., McMurry, T. L., Chen, R., Gode, T., and Victor, T. (2024). Comparison of Waymo rider-only crash data to human benchmarks at 7.1 million miles. *Traffic Injury Prevention.* arXiv:2312.12675.**
Compares Waymo's driverless crash rates to human benchmarks over 7.14 million rider-only miles. It frames the results as a directional, continuous confidence-growth indicator, used together with other methods in a safety case.
- *ShadowFleet:* the target checker (app section 4) does the same kind of comparison for a truck fleet, and the confidence curves show the "confidence growth" idea directly: how the probability of being safer climbs with miles, and how a wrong benchmark makes it climb too fast.

**Scanlon, J. M., McMurry, T. L., Chen, Y.-H., Kusano, K. D., and Victor, T. (2025). From Stoplights to On-Ramps: A Comprehensive Set of Crash Rate Benchmarks for Freeway and Surface Street ADS Evaluation. arXiv:2508.19425 (preprint).**
Extends Waymo's surface-street benchmarks to freeways using public police-reported crash and mileage data for several US urban areas. Two findings matter here: crash rates vary a lot by place (the any-injury rate in Atlanta is about 3.5x Phoenix's, 2.4 vs 0.7 per million miles), so benchmarks need to be location-specific; and the mix of crash types shifts with severity, so doing well on minor crashes doesn't show performance on serious ones.
- *ShadowFleet:* agrees on both points from the trucking side. Its benchmark is built for one named corridor (and the I-10 rerun shows how much a second corridor moves it), and it treats serious/fatal crashes separately, with the severity model and scenario ranking showing that rear-end and single-vehicle crashes make up far more of the serious crashes than of all crashes. It covers heavy trucks on rural and urban interstate between metros, where the Waymo benchmarks cover passenger cars in metro areas.

**Blincoe, L. et al. (2023). *The Economic and Societal Impact of Motor Vehicle Crashes, 2019 (Revised).* NHTSA DOT HS 813 403.**
Source of the underreporting rates (Table 1-3) that both the Waymo papers and ShadowFleet use.

## Safety case standards
**ANSI/UL 4600, *Standard for Safety for the Evaluation of Autonomous Products* (1st ed. 2020; latest ed. 2023).**
A goal-based standard: it requires a claim-based safety case (claims, arguments, evidence) rather than prescribing an engineering method, and works alongside ISO 26262 and ISO 21448.
- *ShadowFleet:* is one piece of evidence such a safety case could cite: a quantified human benchmark for a claim like "at least as safe as a human driver in this ODD," with stated assumptions, sensitivity analysis and limits.

**ISO 21448:2022, *Road vehicles: Safety of the intended functionality (SOTIF).***
Covers hazards from performance limits and unexpected situations rather than component failures, which is why scenario coverage matters.
- *ShadowFleet:* the "what to simulate first" ranking (app section 8) is a data-driven input to that kind of scenario selection: which crash types and conditions most often end in serious injury per mile driven.

## Road safety methods used
**AASHTO *Highway Safety Manual* (2010), Part C predictive method; Hauer, E. et al. (2002), Empirical Bayes estimation.**
Safety performance functions (negative binomial models) combined with each site's own crash history to correct for regression to the mean.
- *ShadowFleet:* the hotspot ranking uses this method unchanged, plus an out-of-time check (rank on 2016-2020, test on 2021-2025).

**Stamatiadis, N. and Deacon, J. A. (1997). Quasi-induced exposure: methodology and insight. *Accident Analysis and Prevention* 29(1), 37-52.**
Using not-at-fault drivers in two-vehicle crashes as a sample of who is on the road.
- *ShadowFleet:* uses it to split truck-miles by light and surface, then checks it against sun position and NOAA hourly rain. The two agree within 4 points (I-45) and 1 point (I-10) for daylight.

## What ShadowFleet adds
1. A matched human benchmark for **heavy trucks on a named freight corridor**, where the published benchmarks focus on passenger cars in cities.
2. **Two exposure estimates that check each other** (crash-based and measured).
3. The same pipeline **rerun on a second corridor** to see which findings hold.
4. Tools that connect the benchmark to decisions: **miles to prove, a target checker, and a scenario ranking for simulation.**

## Links
- Waabi VSSA: https://research-assets.waabi.ai/Waabi%20VSSA/231030%20StAn%20Waabi%20Voluntary%20Safety%20Self-Assessment%2A.pdf
- RAND, Driving to Safety: https://www.rand.org/pubs/research_reports/RR1478.html
- Scanlon et al., benchmarks: https://arxiv.org/abs/2312.13228
- Kusano et al., 7.1M miles: https://arxiv.org/abs/2312.12675
- Scanlon et al., freeway benchmarks: https://arxiv.org/abs/2508.19425
- UL 4600: https://ul.org/UL4600
- Highway Safety Manual, Part C (TxDOT summary): https://www.txdot.gov/manuals/des/tsp/chapter-5-safety-analysis-concepts/5-3-aashto-s-highway-safety-manual--hsm-/5-3-4-hsm-part-c---predictive-method.html
