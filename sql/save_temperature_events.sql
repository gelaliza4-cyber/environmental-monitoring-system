-- Save detected temperature events.
-- Re-running this script must not create duplicates.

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
            PARTITION BY device ORDER BY window_start
        ) AS group_id
    FROM ordered
),
events AS (
    SELECT
        device,
        MIN(window_start) AS event_start,
        MAX(window_start) AS last_elevated_window,
        COUNT(*) AS consecutive_windows
    FROM grouped
    WHERE status = 'elevated'
    GROUP BY device, group_id
    HAVING COUNT(*) >= 2
),
detected_events AS (
    SELECT
        e.device,
        e.event_start,
        CASE
            WHEN next_window.status = 'normal'
            THEN next_window.window_start
            ELSE NULL
        END AS event_end
    FROM events e
    LEFT JOIN classified next_window
        ON next_window.device = e.device
        AND next_window.window_start =
            e.last_elevated_window + INTERVAL '5 minutes'
)
INSERT INTO threshold_events (
    device,
    measurement_type,
    threshold_value,
    started_at,
    ended_at
)
SELECT
    device,
    'temperature',
    25,
    event_start,
    event_end
FROM detected_events
ON CONFLICT DO NOTHING;
