-- Inspect the last five-minute windows in the dataset
-- to determine whether an event can be considered closed.

WITH five_minute_averages AS (
    SELECT
        device,
        TO_TIMESTAMP(
            FLOOR(EXTRACT(EPOCH FROM ts) / 300) * 300
        ) AS window_start,
        COUNT(temp) AS measurement_count,
        ROUND(AVG(temp)::numeric, 2) AS avg_temperature
    FROM measurements
    GROUP BY device, window_start
)
SELECT
    device,
    window_start,
    measurement_count,
    avg_temperature,
    CASE
        WHEN measurement_count < 10 THEN 'insufficient data'
        WHEN avg_temperature > 25 THEN 'above threshold'
        ELSE 'normal'
    END AS temperature_status
FROM five_minute_averages
WHERE device = '1c:bf:ce:15:ec:4d'
ORDER BY window_start DESC
LIMIT 15;
