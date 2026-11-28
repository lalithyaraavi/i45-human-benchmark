-- Rear-end crashes by hour of day: when they happen and how often they turn serious.
SELECT hour,
       COUNT(*)                                               AS rear_end_crashes,
       SUM(CASE WHEN serious_or_fatal THEN 1 ELSE 0 END)      AS serious,
       ROUND(AVG(CASE WHEN serious_or_fatal THEN 1.0 ELSE 0.0 END), 3) AS serious_share
FROM crashes
WHERE collision = 'rear end'
GROUP BY hour
ORDER BY hour;
