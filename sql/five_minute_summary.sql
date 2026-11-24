-- Calculate five-minute environmental summaries per device

SELECT
    device,
    TO_TIMESTAMP(
        FLOOR(EXTRACT(EPOCH FROM ts) / 300) * 300
    ) AS window_start,
    COUNT(*) AS measurement_count,
    ROUND(AVG(temp)::numeric, 2) AS avg_temperature,
    ROUND(AVG(humidity)::numeric, 2) AS avg_humidity,
    ROUND(AVG(co)::numeric, 4) AS avg_co
FROM measurements
GROUP BY
    device,
    window_start
ORDER BY
    device,
    window_start
LIMIT 20;
