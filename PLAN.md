# ShadowFleet: plan

**Question:** How safe is a human truck driver on I-45 between Dallas and Houston, and what would it take for an autonomous truck to show it is safer?

## Built on Waabi's own public framing

| Waabi says (public) | How this project uses it |
|---|---|
| Driverless goal: be "at least as safe as a licensed and unimpaired human driver" in the same operational design domain, on the same base vehicle (Voluntary Safety Self-Assessment, sec. 3.1) | Two benchmarks: **all human drivers** vs. **unimpaired human drivers only** (drop crashes where CRIS lists alcohol, drugs, fatigue or asleep as a contributing factor), each matched to the same conditions. |
| "Critical events are all safety relevant conflicts and all types of collisions" (VSSA 4.1) | Use the term "critical events" for the crash tiers in the memo and app. |
| Deployments can be limited "to a maximum number of miles", and scope expands as deployments scale (VSSA 4.1) | The miles-to-prove calculator: how many miles before each claim can be supported, by condition and segment. |
| Driverless service should be "as reliable as or more reliable than a fleet of human driven vehicles" in the ODD (VSSA sec. 6) | Fleet-level confidence curve: probability the AV fleet beats the human benchmark as miles accumulate. |
| Mixed Reality Testing explores cases "that would require billions of real-world miles to encounter even once" (Waabi blog, July 2025) | Put a number on it for I-45: real-world miles needed to show a 20% improvement in serious/fatal crashes. |
| Simulator realism score of 99.7% (Waabi blog, March 2025) | Memo context: why simulation evidence matters once real miles are counted. |
| "Nearly 200 trips in 2026 with zero safety incidents" for a Fortune 50 retailer (Waabi blog, 2026) | What ~48k illustrative miles with zero critical events does and does not establish yet. |
| 2 NHTSA Standing General Order reports, Aug 2026, both on this corridor | Context only, stated neutrally. No fault assigned. |

## Days

- [x] **Day 1:** CRIS crash pull (13,059 crashes), roadway truck volumes, public sources
- [x] **Day 2:** clean data, year-specific truck miles (12.16B), benchmark by severity/county/year, underreporting correction
- [x] **Day 3:** exposure by condition (day/night, wet/dry); unimpaired-driver benchmark; regression (negative binomial on segments); bias finding framed as an A/B test of two benchmark models (naive vs. condition-matched)
- [x] **Day 4:** confidence curve, "where to prove it first" (safest to drive vs. fastest to prove), sensitivity chart, Streamlit app with I-45 map and sliders
- [x] **Upgrades:** Empirical Bayes hotspots with out-of-time validation; measured exposure (sun position, hourly truck profile, NOAA rain); crash severity model with time split and calibration; one-command pipeline, tests and CI; EXPLAINER.md
- [x] **Generalize:** reran on I-10 Houston-San Antonio; findings hold
- [x] **Match the posting:** scenario ranking, target checker, related work, SQL, highway switch
- [ ] **Day 5:** 1-page memo in Waabi's terms, deploy app, portfolio page

## Tone
Show what Waabi's stated approach implies, with numbers from its own lane. Never a gotcha.
