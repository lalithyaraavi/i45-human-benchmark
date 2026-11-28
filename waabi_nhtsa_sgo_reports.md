# Waabi in NHTSA's Standing General Order crash reports

Checked 2026-11-28 against NHTSA's own CSVs:
- Current file: https://static.nhtsa.gov/odi/ffdd/sgo-2021-01/SGO-2021-01_Incident_Reports_ADS.csv (1,792 reports) -> **2 Waabi reports**
- Archive 2021-2025: https://static.nhtsa.gov/odi/ffdd/sgo-2021-01/Archive-2021-2025/SGO-2021-01_Incident_Reports_ADS.csv (2,295 reports) -> 0 Waabi reports

| Report ID | Month | Place | Road | Other vehicle | Waabi truck | Other vehicle's movement | Highest injury alleged | Conditions |
|---|---|---|---|---|---|---|---|---|
| 33504-16695 | Aug 2026, 08:05 | Hutchins, TX (Dallas County, on the I-45 corridor) | Highway / freeway, 3 lanes, right lane, ~57 mph | Pickup truck | Peterbilt 579, proceeding straight, contact on its left side | Lane / road departure, contact on its right side | Property damage, no injuries | Clear |
| 33504-16549 | Aug 2026, 10:26 | Fairfield, TX (Freestone County, on the I-45 corridor) | Highway / freeway, 2 lanes, right lane | Heavy truck | Peterbilt 579, proceeding straight, contact at its rear | Passing, contact on its right side | Minor injury, no hospitalization (alleged) | Clear |

Notes for the memo (keep it neutral):
- Both narratives are partly redacted as confidential business information.
- Report 16549's narrative says the Waabi operator disengaged; the redaction hides the sequence, so don't claim whether the ADS was engaged at contact.
- In both, the other vehicle was the one changing position (lane departure, passing). NHTSA reports don't assign fault, so don't either.
- SGO reporting applies if the ADS was engaged within 30 seconds of the crash. That's a broader rule than Waabi's own "safety incident" definition, so "zero safety incidents" and "2 SGO reports" are not necessarily in conflict.
- Both crashes are sideswipe/rear-contact types, which matches the most common human truck crash types on I-45 (sideswipes 47% of main-lane truck crashes).
- NHTSA reports have no miles-driven denominator, so they can't be turned into a rate on their own.
