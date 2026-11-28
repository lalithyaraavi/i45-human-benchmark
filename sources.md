# I-45 Human Benchmark: sources and Waabi public claims

Collected 2026-11-28. Everything here is public. Re-check links before the memo goes out.

## Waabi's public operating claims (for item 7: "what their numbers do and don't prove")

| Claim | Source | Notes |
|---|---|---|
| "Nearly 200 trips in 2026 with zero safety incidents and 100% on-time pickup and delivery" for one Fortune 50 retail customer | Waabi blog, "80% Growth on Long Haul's Toughest Corridor": https://waabi.ai/insights/80percent-growth-on-long-hauls-toughest-corridor | Trips, not miles. Dallas-Houston is roughly 240 mi one way, so ~200 trips is roughly 48,000 mi (your estimate, label it as one). Safety driver/observer on board. |
| Warrior Logistics: "100% on-time pick-up and delivery and zero safety incidents" since commercial ops began earlier in 2026 | FreightWaves, Oct 2026: https://freightwaves.com/news/waabi-warrior-logistics-autonomous-freight-dallas-houston ; AJOT: https://www.ajot.com/news/waabi-and-warrior-logistics-partner-on-autonomous-trucking-operations-in-texas | No trip or mile count given. |
| Volvo VNL Autonomous + Waabi Driver hauling Warp freight on Dallas-Houston, observer in driver's seat, started Oct 5, 2026 | Volvo press release: https://www.volvogroup.com/en/news-and-media/news/2026/oct/volvo-and-waabi-kick-off-customer-operations-in-texas--starting-with-warp-tm-.html ; FreightWaves: https://www.freightwaves.com/news/waabi-volvo-warp-autonomous-ltl-customer-operations | Driverless runs on the Volvo truck expected to start next year per FreightWaves. |
| 300-mile Dallas-San Antonio route driven autonomously with "no interventions," no prior route data (Sept 22, 2026) | https://theroboticsmedia.com/article/waabi-driver-300-mile-dallas-san-antonio-no-prior-data-volvo-2027-september-22-2026 | Single run. Useful as an example of how little one run proves. |
| Driverless launch waits on Volvo platform validation | Fortune, Jan 28, 2026: https://fortune.com/2026/01/28/waabi-fundraise-valuation-1-billion-partners-with-uber-robotaxis-self-driving/ | Context for why the benchmark matters now. |
| Waabi's own safety framing ("critical events" = all safety-relevant conflicts and collisions) | Waabi Voluntary Safety Self-Assessment (2023): https://research-assets.waabi.ai/Waabi%20VSSA/231030%20StAn%20Waabi%20Voluntary%20Safety%20Self-Assessment%2A.pdf | Read before writing the memo. Use their terms. |
| Waabi asks the AV industry to disclose safety data; offers regulators access to its simulator | FreightWaves: https://www.freightwaves.com/news/waabi-ceo-sees-success-in-simulation-wants-av-industry-to-disclose-safety-data | Good framing hook for the memo. |

### Handle carefully
- **NHTSA crash reports:** a law-firm summary of NHTSA's Standing General Order data lists **2 Waabi incident reports** through Aug 2026 (https://www.reyeslaw.com/blog/nhtsa-self-driving-robotaxi-crash-data/). Verify in NHTSA's own CSV (https://www.nhtsa.gov/laws-regulations/standing-general-order-crash-reporting) before using. "Zero safety incidents" and "2 reportable crashes" can both be true (different definitions, fault not assigned, safety driver on board). Present it neutrally, never as a gotcha.
- **Total autonomous miles:** Waabi has not published a total. A SWOT-style site claims ~150k miles; it is not a reliable source, so don't use it. Use "illustrative mileage" sliders instead.

## Data sources

| Need | Source | Notes |
|---|---|---|
| I-45 truck crashes (human benchmark numerator) | TxDOT CRIS Query: https://cris.dot.state.tx.us/public/Query/app/home | Public, 2016+ (10 yrs + current). Filter by roadway, county, commercial motor vehicle. Tabular output needs < 50,000 crashes per query, so split by year if needed. |
| CRIS field definitions | CRIS public extract spec / data dictionary (TxDOT crash data page): https://www.txdot.gov/data-maps/crash-reports-records/crash-data-analysis-statistics.html | Severity uses KABCO (K fatal, A serious, B minor, C possible, O none). |
| I-45 truck volumes (denominator) | TxDOT STARS II (AADT + percent trucks / T-factor + classification counts): https://www.txdot.gov/data-maps/traffic-count-maps.html | Pick count stations along I-45 between Dallas and Houston counties. |
| AV crash reports | NHTSA SGO CSV: https://www.nhtsa.gov/laws-regulations/standing-general-order-crash-reporting | Monthly release. Filter to Waabi. |

## Counties on the I-45 Dallas-Houston corridor (for the CRIS filter)
Dallas, Ellis, Navarro, Freestone, Leon, Madison, Walker, Montgomery, Harris.
(Check on a map before querying; Limestone and Grimes do not carry I-45 mainlanes.)

## Methods to cite
- RAND, Kalra & Paddock (2016), "Driving to Safety": https://www.rand.org/pubs/research_reports/RR1478.html (miles needed to show AV safety)
- Scanlon et al. (Waymo), "Benchmarks for Retrospective ADS Crash Rate Analysis Using Police-Reported Crash Data": https://arxiv.org/abs/2312.13228 (underreporting correction, benchmark pitfalls)
- Kusano et al. (Waymo), rider-only crash rate comparison: https://arxiv.org/abs/2312.12675 ("continuous confidence growth" framing)
