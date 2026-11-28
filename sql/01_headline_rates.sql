-- Headline rates: all truck-involved crashes and serious/fatal (KABCO K or A) per truck-mile.
-- Inputs: crashes = data/clean/crashes_clean.csv, exposure = data/clean/exposure_county_year.csv
WITH miles AS (
    SELECT SUM(truck_miles) / 1e6 AS truck_miles_m FROM exposure
)
SELECT
    COUNT(*)                                             AS crashes,
    SUM(CASE WHEN serious_or_fatal THEN 1 ELSE 0 END)    AS serious,
    ROUND(ANY_VALUE(m.truck_miles_m), 1)                 AS truck_miles_m,
    COUNT(*) / ANY_VALUE(m.truck_miles_m)                AS rate_per_m,
    100 * SUM(CASE WHEN serious_or_fatal THEN 1 ELSE 0 END) / ANY_VALUE(m.truck_miles_m) AS serious_per_100m
FROM crashes, miles AS m;
