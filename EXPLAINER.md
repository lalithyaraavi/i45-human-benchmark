# Methods explained

Each method in plain English: what it is, a worked example with numbers from this data, and the questions it usually raises.

Contents: [1. Crash rate benchmark](#1-crash-rate-benchmark) · [2. Underreporting](#2-underreporting-correction) · [3. Quasi-induced exposure](#3-quasi-induced-exposure-qie) · [4. Unimpaired benchmark](#4-unimpaired-benchmark) · [5. Naive vs matched](#5-naive-vs-matched-benchmark-the-bias-finding) · [6. Miles to prove](#6-miles-to-prove) · [7. Confidence curves](#7-confidence-curves) · [8. Measured exposure](#8-measured-exposure-check) · [9. Empirical Bayes hotspots](#9-empirical-bayes-hotspots) · [10. Severity model](#10-crash-severity-model) · [11. Sensitivity](#11-sensitivity-analysis) · [12. Second corridor](#12-second-corridor-i-10) · [13. Target checker](#13-target-checker) · [14. What to simulate first](#14-what-to-simulate-first) · [15. SQL](#15-sql-versions) · [16. Safety case](#16-safety-case)

---

## 1. Crash rate benchmark

**In plain English.** A crash count means nothing without knowing how much driving produced it. So every rate here is crashes divided by truck-miles. Truck-miles come from TxDOT traffic counts: daily vehicles × truck share × segment length × 365, added up for every main-lane segment and every year.

**Worked example.** 9,774 truck crashes on 12,156 million truck-miles (2016-2025) = **0.80 crashes per million truck-miles**. Serious or fatal: 418 / 12,156M = **3.44 per 100 million**. The 95% interval on the any-crash rate is 0.79 to 0.82 (exact Poisson).

**Common questions**
- *Why exact Poisson intervals and not ± 1.96 × SE?* Crashes are counts of rare events. For big counts the two agree, but for serious crashes in one county or one condition the counts are small and the normal approximation gives intervals that are too narrow or go below zero.
- *Why per truck-mile and not per truck or per trip?* Waabi's safety claim is about driving the same roads in the same conditions, and miles are what an AV fleet accumulates. Per-trip rates would mix in trip length.
- *What's the weakest input?* Truck share of traffic. TxDOT only publishes the current year's share, so it's held fixed for all 10 years. The sensitivity analysis (section 11) moves it ±20%.

## 2. Underreporting correction

**In plain English.** Police don't record every crash. NHTSA estimates that about 60% of property-damage-only crashes and 32% of injury crashes never get reported, while fatal crashes essentially always do. Dividing each reported rate by the share that gets reported gives an estimate of the true rate.

**Worked example.** Property damage only: 0.578 reported per M ÷ (1 − 0.597) = 1.43. Injury: 0.213 ÷ (1 − 0.319) = 0.31. Fatal stays 0.012. Total: **0.80 reported → about 1.76 per M including unreported crashes.**

**Common questions**
- *Why not apply it everywhere?* The factors are national and for all vehicles, not Texas trucks. So it's shown as a side estimate and a sensitivity bar, and the headline uses police-reported crashes. Serious and fatal crashes aren't affected because they're almost always reported.
- *Why does it matter for an AV?* An AV fleet logs every contact, including ones a human driver would never report. Comparing complete AV logs to police-reported human crashes would make the AV look worse than it is.
- *Source?* Blincoe et al. 2023, NHTSA DOT HS 813 403, Table 1-3.

## 3. Quasi-induced exposure (QIE)

**In plain English.** Traffic counts say how many miles trucks drove, but not how many of those miles were at night or in the rain. QIE fills that gap: in a two-vehicle crash where only one driver was at fault, the not-at-fault truck was basically just "there," so where and when those trucks were is a sample of normal truck driving. The share of not-at-fault trucks crashing at night estimates the share of truck-miles driven at night.

**Worked example.** Among not-at-fault trucks in two-vehicle, one-at-fault crashes, 65.7% were in daylight and 17.1% were on wet roads. So the estimate is that 65.7% of truck-miles are in daylight. Within rural segments, that makes the daylight serious-crash rate 0.70 × the overall rural rate.

**Common questions**
- *What's the key assumption?* That the not-at-fault driver's presence is random with respect to conditions. It breaks if, say, not-at-fault drivers are also more likely to be on the road at certain times for reasons tied to crash risk. That's why section 8 checks it against measured exposure.
- *Why is QIE used only within rural/urban and not for location?* QIE flattened the rural vs urban difference (0.76 vs 0.84 per M) compared with actual segment traffic counts (0.39 vs 1.17). Measured counts beat an estimate, so location uses segments and QIE only splits day vs night inside each area.
- *How was "at fault" decided?* From CRIS unit-level contributing factors: a unit with any driver contributing factor is at fault, and only crashes with exactly two units and exactly one at fault are used.

## 4. Unimpaired benchmark

**In plain English.** Waabi's safety self-assessment says the goal is to be "at least as safe as a licensed and unimpaired human driver." So a second benchmark removes crashes where the truck driver was impaired: alcohol, drugs, fatigue or falling asleep, medication or illness listed as a factor, or a positive test.

**Worked example.** Serious or fatal crashes go from 418 to 392, so the rate drops from 3.44 to **3.22 per 100M (−6%)**. Fatal drops more (−9%). The bar the AV has to clear gets slightly higher.

**Common questions**
- *Why remove the crash but keep the miles?* Impaired miles can't be measured, and they're a small share of all miles. Keeping them makes the unimpaired rate a small underestimate, which is the conservative direction for the AV.
- *Why only the truck driver's impairment?* Waabi's bar is about the driver being replaced. Removing crashes caused by impaired *other* drivers would be −23%, but an AV still has to share the road with them.
- *Is this cherry-picking against humans?* It's the comparison Waabi wrote down. Both versions are shown.

## 5. Naive vs matched benchmark (the bias finding)

**In plain English.** An early AV deployment runs in easier conditions, like daylight on rural highway. Comparing it to *all* human driving, including night and dense city traffic, makes humans look worse than they are in those same conditions. This is set up like an A/B test of two benchmark models: same AV, two choices of comparison.

**Worked example.** Rural serious-crash rate 2.57 per 100M × daylight multiplier 0.70 = **1.79 matched**, vs **3.44 naive**. The naive benchmark overstates human serious-crash risk by **92% (95% interval 53-147%)**. With measured exposure (section 8) it's 111%. An AV "50% safer than the average trucker" in that domain would be roughly as safe as the drivers it replaces.

**Common questions**
- *Is daylight rural really Waabi's domain?* No, it's illustrative. The point is the method: whatever the real domain is, the benchmark should be built for it.
- *How was the interval computed?* Monte Carlo: resample crash counts (Poisson) and the daylight share (from the QIE counts), recompute the matched rate 4,000 times, take the 2.5th and 97.5th percentiles.
- *What about traffic density, weather, road type?* Area type already captures most of the density difference. Wet roads lower serious-crash rates here (people slow down), so leaving weather out is conservative.

## 6. Miles to prove

**In plain English.** How many driverless miles before a statistician would accept "the AV is X% safer than humans"? Set it up as a one-sided Poisson test: assume the AV really is X% safer, then find the miles where the test would reject "no safer than humans" 80% of the time at the 5% level. If there are zero events, there's a shortcut: the "rule of three," 3 ÷ human rate.

**Worked example.** Matched serious/fatal rate 1.79 per 100M. Showing 20% safer takes **~8.0 billion miles** (8.5B against the unimpaired bar). With zero serious crashes: 3 ÷ (1.79 / 100M) = **~167 million miles** (178M unimpaired) just to rule out "no safer."

**Common questions**
- *Why 80% power?* Standard in study design. It means if the AV truly is 20% safer, the test detects it 4 times out of 5.
- *Why not use any crash, which needs fewer miles?* It does: 358M miles for 20% better. But serious crashes are what the safety claim is really about, and low-severity crash counts depend on reporting.
- *Does this mean Waabi can't make a safety case?* No. It means real-world miles alone can't carry it yet, which is why Waabi leans on simulation and why the evidence will build in stages.

## 7. Confidence curves

**In plain English.** Instead of a yes/no test, ask: after M miles and k serious crashes, how likely is it that the AV's true rate is below the human rate? Using a Jeffreys prior, the AV's rate follows a Gamma(0.5 + k, M) distribution, and the probability is just the share of that distribution below the benchmark.

**Worked example.** Take an AV that is *exactly* as safe as matched humans on any crash (0.40 per M). After 10M miles, judged against the **naive** benchmark (0.80), it shows about **94% "probability safer."** Judged against the matched benchmark it's about 47%, which is the honest answer: no evidence either way.

**Common questions**
- *Why Jeffreys and not a flat prior?* It's the standard non-informative prior for a Poisson rate and gives sensible intervals with zero events.
- *What's "false confidence"?* The 94% above. A wrong benchmark doesn't just shift the number, it makes evidence look strong when there isn't any.
- *How would this be used in practice?* As a running dashboard: plot probability-safer against miles for each operating domain, with the matched benchmark, and expand the domain when the curve clears a pre-set threshold.

## 8. Measured exposure check

**In plain English.** QIE (section 3) estimates day/night and wet/dry miles from crash data. This check measures them independently. Daylight: the sun's elevation at each county's location every 10 minutes for 10 years, weighted by when trucks drive (PennDOT's interstate truck hourly profile). Wet roads: NOAA hourly rain at 5 airports along the corridor, counting an hour as wet if it rained in that hour or the 2 before.

**Worked example.** Measured daylight share **69.9%** vs QIE **65.7%**. Measured wet share **15.1%** vs QIE **17.1%**. Close, so QIE holds up. With measured exposure the night serious-crash rate is **6.49 vs 2.14 per 100M in daylight (3.0x)**, and the matched benchmark becomes 1.63, so the bias finding gets stronger (111% overstatement).

**Common questions**
- *Why PennDOT's truck profile for Texas?* TxDOT's hourly classification data isn't available in bulk. Interstate truck timing is similar across states (midday peak, overnight low). A flat 24-hour profile is the sensitivity case: 50.7% daylight.
- *How is sun position computed?* NOAA's solar position equations, vectorized over every 10-minute step in Central time. Daylight = sun above −0.833° (the standard sunrise definition). A test checks Huntsville at solar noon in June ≈ 82.7°.
- *Why "this hour or 2 before" for wet?* Roads stay wet after rain stops. Rain-hour only gives 10.1%, shown as the lower bound.

## 9. Empirical Bayes hotspots

**In plain English.** Ranking road sites by raw crash rate rewards bad luck: a short site with a few serious crashes tops the list, then looks normal next year (regression to the mean). Empirical Bayes, the Highway Safety Manual method, blends each site's own count with what a model predicts for similar sites. The noisier the site's count, the more weight goes on the model.

**Worked example.** Site 0092-02 (Dallas, ~1.9 miles) had **13** serious crashes on 128M truck-miles. A negative binomial model (traffic per lane + area type, truck-miles as exposure) predicts **4.65** for a site like it. Overdispersion α = 0.161, so weight on the model w = 1 / (1 + 0.161 × 4.65) = **0.57**. EB estimate = 0.57 × 4.65 + 0.43 × 13 = **8.2**. Still the top serious-crash site, but less extreme than raw.

**Validation (out of time).** Rank sites using 2016-2020 only, then check against 2021-2025:

| Serious/fatal | Error predicting later counts | Later serious crashes at top-15 flagged sites |
|---|---|---|
| Raw rate | 1.54 | 32 |
| Empirical Bayes | **1.23 (−20%)** | **36** |

For all crashes the gain is smaller (error 9.46 vs 9.99) because counts are large and the model barely shrinks them. Serious crashes per site are few, so no method ranks them very well; the model-only prediction does about as well as EB on error. EB's value here is that it stops chasing noise.

**Common questions**
- *Why negative binomial and not Poisson?* Site crash counts vary more than Poisson allows (α > 0). That extra variance is exactly what sets the EB weight.
- *Why ~2-mile sites?* Long enough to have crashes, short enough to point at a specific interchange. Sites are TxDOT control sections split every 2 milepoints.
- *What would be done with this?* Flag sites for scenario mining and simulation testing: the interchanges where human truck drivers get into serious crashes more than traffic explains.

## 10. Crash severity model

**In plain English.** Given that a truck crash happened, what makes it serious or fatal? Two models predict it from crash type, light, weather, road surface, time of day, weekend, work zone, speed limit and lanes. They're trained on 2016-2022 and tested on 2023-2025, so the test is on crashes the model never saw, from later years.

**Worked example.** 4.2% of test crashes were serious. Logistic regression: **AUC 0.78**; gradient boosting: 0.76, so the simpler model wins. Calibration is good: when the model says 10%, about 10% were serious. Crash type matters most (sideswipes have **0.28×** the odds of an angle crash), then time of day (8-11 pm has **2.4×** the odds of 4-7 pm, midnight-5 am **1.9×**). Wet roads: **0.5×**.

**Common questions**
- *Why a time split instead of a random split?* A random split leaks: crashes from the same year share conditions and reporting habits. Testing on later years is what deployment looks like.
- *Why report average precision and Brier score too?* With a 4% base rate, AUC alone can look good while the model is useless for finding serious crashes. AP (0.12 vs 0.04 base) and calibration show it's genuinely informative.
- *Why would crash type be "cheating"?* It's known only after the crash. That's fine here: the question is what makes crashes serious, not predicting crashes in advance. It points simulation at the crash types and hours where outcomes are worst.

## 11. Sensitivity analysis

**In plain English.** Every estimate rests on assumptions. A tornado chart moves one assumption at a time to a plausible low and high and shows how much the matched benchmark and miles-to-prove change.

**Worked example (serious/fatal, matched).** Base 1.79 per 100M. Truck share ±20%: 1.50 to 2.24. Statistical uncertainty: 1.41 to 2.18. Imputed early traffic counts ±10%: 1.77 to 1.82. Unimpaired: 1.68. Every case stays well below the naive 3.44, so the bias finding holds under all of them.

**Common questions**
- *Which assumption matters most?* Truck share of traffic, then statistical noise. Data collection on truck volumes would tighten the benchmark more than more crash years.
- *Why does underreporting only move the any-crash bar?* Serious and fatal crashes are almost always reported.
- *What isn't covered?* Changes in truck safety technology over the decade, and whether Texas trucks differ from the national underreporting factors.

## 12. Second corridor (I-10)

**In plain English.** One road can fool you: a pattern might be a quirk of I-45 rather than something about truck driving. So the same code ran on I-10 between Houston and San Antonio, a corridor of similar length with its own counties, traffic and weather stations. Only the settings in `src/corridor.py` change.

**Worked example.** Matched (daylight, rural) serious/fatal benchmark: **1.79 per 100M on I-45, 1.80 on I-10**. Naive overstates it by 92% on I-45 and 77% on I-10, and both intervals sit well above zero. QIE daylight share vs measured: 69% vs 70% on I-10. Miles to prove 20% safer: ~8.5B on both.

**Common questions**
- *What didn't replicate?* The night effect is smaller on I-10 (serious crashes 2.1x vs 3.0x more likely per mile at night), so the gap between the fastest and slowest place to build evidence shrinks from 3.6x to 2.7x.
- *Why I-10 Houston-San Antonio?* It has the same shape as I-45: two big metros joined by well over 100 miles of rural interstate, so the same daylight, rural domain exists on it. It shares Harris County, but almost all of its miles are on different road.
- *What was hard about it?* Weather. Three airports in the middle of the corridor only file a rain value when it rains, so they can't give a share of hours. Those counties use the nearest airport that reports every hour.

## 13. Target checker

**In plain English.** Miles-to-prove looks forward: how many miles will it take? The target checker looks backward: given the miles a fleet has driven and the crashes it had, does it clear the bar yet? It passes only if the 95% upper bound on the AV's crash rate is below the target, which is the same as a one-sided exact Poisson test at the 5% level.

**Worked example.** Target: Waabi's bar on I-45, matched + unimpaired, 1.68 serious crashes per 100M truck-miles. A fleet with 50M miles and zero serious crashes: upper bound 5.99 per 100M, so **not proven yet** (81% probability it's below the target). It needs 128M more crash-free miles: 3.0 / (1.68 per 100M) = 178M in total. With 1 serious crash, the bar moves to 282M miles (4.74 / 1.68 per 100M).

**Common questions**
- *Why the upper bound and not the observed rate?* Zero crashes in 50M miles is a rate of zero, but that happens 43% of the time even for a fleet exactly at the target. The bound accounts for luck.
- *What does "worse than the target" mean?* The 95% lower bound is above the target: the fleet is crashing more than the bar allows, with confidence.
- *What's missing?* The benchmark is treated as known. A fuller version would carry its uncertainty (section 11) into the test.

## 14. What to simulate first

**In plain English.** A simulator can test anything, so the question is what to test first. Every crash goes into a cell by crash type, light and road surface. Each cell gets a rate: serious crashes per 100M truck-miles driven in that condition. Truck-miles in a condition come from the measured day/night and wet/dry shares. Cells are ranked by that rate.

**Worked example.** Rear-end, dark, dry road on I-45: 96 serious crashes. Truck-miles driven dark and dry: 12,156M x 30.1% dark x 84.9% dry = 3,101M. Rate: 96 / 3,101M = **3.1 per 100M**, the highest of the 20 cells, and 23% of all serious crashes. The top 6 cells ("test first") cover 68% of serious crashes. I-10 gives the same #1.

**Common questions**
- *Why rate per mile and not just counts?* Counts favour the most common conditions (daylight, dry). A simulator needs to know which situations are dangerous per mile driven in them.
- *Why shrink the serious share?* A cell with 7 crashes and 1 serious one would show 14%. Shrinking toward the corridor average (beta prior, about 60 crashes' worth) keeps small cells from jumping to the top, the same idea as Empirical Bayes.
- *What's the assumption?* Light and surface are treated as independent when splitting miles. Rain at night vs day isn't measured separately here.

## 15. SQL versions

**In plain English.** The core numbers (headline rates, county rates, rural vs urban, scenario cells, rear-ends by hour) are also written as SQL in `sql/` and run with DuckDB on the same CSVs. A test checks that SQL and pandas give identical answers.

**Worked example.** `sql/05_night_rear_end_by_hour.sql` shows rear-end crashes between midnight and 2 am are serious 22-25% of the time, against 2-4% between 6 and 9 am.

**Common questions**
- *Why DuckDB?* It runs SQL directly on CSV files with no database server, so the queries run anywhere the pipeline does.
- *Why both SQL and pandas?* Two independent implementations catching each other's mistakes, and SQL is what most safety data teams query with.

## 16. Safety case

**In plain English.** A safety case is the argument a company makes that a system is ready: a top claim, broken into smaller claims, each backed by evidence. Goal Structuring Notation (GSN) draws it as a tree, and it's the format UL 4600 safety cases are often written in. This one puts Waabi's own claim at the top and ShadowFleet's results underneath as evidence.

**Worked example.** Top claim (G1): the AV is at least as safe as a licensed, unimpaired human truck driver in the I-45 daylight, rural ODD. It splits three ways:
- **G2, the benchmark is 1.68 per 100M:** backed by the crash and mileage counts (E1), the measured vs estimated daylight share, 70% vs 66% (E2), and the I-10 rerun plus sensitivity (E3). Fully supported.
- **G3, the AV's record clears it:** the test is fixed in advance (E4: exact Poisson, 8.5B miles for 20% safer, 178M at zero crashes), but the fleet data itself (G3.2) is open.
- **G4, the riskiest scenarios are covered:** the ranking identifies them (E6), but simulation results (G4.2) are open.

**Common questions**
- *Why show the gaps?* A safety case that claims everything is supported isn't credible. Marking G3.2 and G4.2 as open shows exactly which data would close the argument.
- *Why fix the test before the data?* So the bar can't be moved after the results come in. The miles-to-prove numbers set it in advance.
- *What's missing compared to a real one?* Hazard analysis, system-level claims (perception, planning, hardware), and operational processes. This covers only the statistical "as safe as a human" part.
