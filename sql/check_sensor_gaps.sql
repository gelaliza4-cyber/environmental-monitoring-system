-- Detect unusually long intervals between sensor readings

WITH reading_intervals AS (
    SELECT
        m.device,
        LAG(m.ts) OVER (
            PARTITION BY m.device
            ORDER BY m.ts
        ) AS previous_reading,
        m.ts AS current_reading,
        d.expected_interval_seconds
    FROM measurements m
    JOIN devices d
        ON m.device = d.device
),
sensor_gaps AS (
    SELECT
        device,
        previous_reading,
        current_reading,
        ROUND(
            EXTRACT(EPOCH FROM (
                current_reading - previous_reading
            ))::numeric, 2
        ) AS gap_seconds,
        expected_interval_seconds
    FROM reading_intervals
    WHERE previous_reading IS NOT NULL
)
SELECT
    device,
    previous_reading,
    current_reading,
    gap_seconds,
    expected_interval_seconds
FROM sensor_gaps
WHERE gap_seconds > 30
ORDER BY device, previous_reading;
