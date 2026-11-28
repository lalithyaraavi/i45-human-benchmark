-- Rural vs urban segments: crash rate, serious/fatal rate and how often a crash is serious.
SELECT CASE WHEN area = 'rural' THEN 'rural' ELSE 'urban' END   AS area,
       SUM(crashes)                                              AS crashes,
       SUM(ka)                                                   AS serious,
       SUM(truck_miles_m)                                        AS truck_miles_m,
       SUM(crashes) / SUM(truck_miles_m)                         AS rate_per_m,
       100 * SUM(ka) / SUM(truck_miles_m)                        AS serious_per_100m,
       SUM(ka) / SUM(crashes)                                    AS serious_share
FROM segments
GROUP BY 1
ORDER BY 1;
