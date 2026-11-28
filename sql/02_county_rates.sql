-- Crash and serious/fatal rates by county, over all 10 years.
WITH miles AS (
    SELECT county, SUM(truck_miles) / 1e6 AS truck_miles_m
    FROM exposure
    GROUP BY county
),
counts AS (
    SELECT county,
           COUNT(*) AS crashes,
           SUM(CASE WHEN serious_or_fatal THEN 1 ELSE 0 END) AS serious
    FROM crashes
    GROUP BY county
)
SELECT c.county,
       c.crashes,
       c.serious,
       m.truck_miles_m,
       c.crashes / m.truck_miles_m        AS rate_per_m,
       100 * c.serious / m.truck_miles_m  AS serious_per_100m
FROM counts AS c
JOIN miles AS m USING (county)
ORDER BY rate_per_m DESC;
