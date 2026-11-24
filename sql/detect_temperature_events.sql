-- Detect sustained temperature events.
-- An event requires two consecutive five-minute
-- windows with average temperature above 25°C.
-- A normal window closes an event.
-- Missing or insufficient data does not prove recovery.

WITH five_minute_averages AS (
    SELECT
        device,
        TO_TIMESTAMP(
            FLOOR(EXTRACT(EPOCH FROM ts) / 300) * 300
        ) AS window_start,
        COUNT(temp) AS measurement_count,
        AVG(temp) AS avg_temperature
    FROM measurements
    GROUP BY device, window_start
),
classified AS (
    SELECT
        device,
        window_start,
        avg_temperature,
        CASE
            WHEN measurement_count < 10 THEN 'unknown'
            WHEN avg_temperature > 25 THEN 'elevated'
            ELSE 'normal'
        END AS status
    FROM five_minute_averages
),
ordered AS (
    SELECT
        *,
        LAG(window_start) OVER (
            PARTITION BY device ORDER BY window_start
        ) AS previous_window,
        LAG(status) OVER (
            PARTITION BY device ORDER BY window_start
        ) AS previous_status
    FROM classified
),
grouped AS (
    SELECT
        *,
        SUM(
            CASE
                WHEN status = 'elevated'
                     AND previous_status = 'elevated'
                     AND window_start - previous_window
                         = INTERVAL '5 minutes'
                THEN 0
                ELSE 1
            END
        ) OVER (
            PARTITION BY device
            ORDER BY window_start
        ) AS group_id
    FROM ordered
),
events AS (
    SELECT
        device,
        group_id,
        MIN(window_start) AS event_start,
        MAX(window_start) AS last_elevated_window,
        COUNT(*) AS consecutive_windows,
        MAX(avg_temperature) AS highest_temperature
    FROM grouped
    WHERE status = 'elevated'
    GROUP BY device, group_id
    HAVING COUNT(*) >= 2
)
SELECT
    e.device,
    e.event_start,
    CASE
        WHEN next_window.status = 'normal'
        THEN next_window.window_start
        ELSE NULL
    END AS event_end,
    e.consecutive_windows,
    ROUND(e.highest_temperature::numeric, 2)
        AS highest_average_temperature
FROM events e
LEFT JOIN classified next_window
    ON next_window.device = e.device
    AND next_window.window_start =
        e.last_elevated_window + INTERVAL '5 minutes'
ORDER BY e.device, e.event_start;
