-- Crash type x light x road surface: counts behind the "what to simulate first" ranking.
SELECT collision,
       CASE WHEN light = 'daylight' THEN 'daylight' ELSE 'dark/twilight' END AS light,
       CASE WHEN surface = 'dry' THEN 'dry' ELSE 'wet' END                   AS surface,
       COUNT(*)                                                              AS crashes,
       SUM(CASE WHEN serious_or_fatal THEN 1 ELSE 0 END)                     AS serious,
       AVG(CASE WHEN serious_or_fatal THEN 1.0 ELSE 0.0 END)                 AS serious_share
FROM crashes
WHERE light <> 'unknown' AND surface <> 'unknown'
GROUP BY ALL
ORDER BY serious DESC, crashes DESC;
