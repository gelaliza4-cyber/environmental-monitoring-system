WITH monitoring_period AS (
    SELECT
        DATE_BIN(
            INTERVAL '5 minutes',
            MIN(ts),
            TIMESTAMPTZ '1970-01-01 00:00:00+00'
        ) AS first_window,
        DATE_BIN(
            INTERVAL '5 minutes',
            MAX(ts),
            TIMESTAMPTZ '1970-01-01 00:00:00+00'
        ) AS last_window
    FROM measurements
),

expected_windows AS (
    SELECT GENERATE_SERIES(
        first_window,
        last_window,
        INTERVAL '5 minutes'
    ) AS window_start
    FROM monitoring_period
),

actual_batches AS (
    SELECT
        window_start,
        BOOL_OR(status = 'success') AS successful,
        BOOL_OR(status = 'failed') AS failed,
        BOOL_OR(status = 'running') AS running
    FROM processing_batches
    WHERE batch_type = 'monitoring'
      AND SPLIT_PART(batch_key, '_', 1) = :'run_id'
    GROUP BY window_start
),

classified_windows AS (
    SELECT
        e.window_start,
        CASE
            WHEN a.successful THEN 'success'
            WHEN a.running THEN 'running'
            WHEN a.failed THEN 'failed'
            ELSE 'missing'
        END AS status
    FROM expected_windows e
    LEFT JOIN actual_batches a
        ON e.window_start = a.window_start
)

SELECT
    COUNT(*) AS expected_windows,
    COUNT(*) FILTER (
        WHERE status = 'success'
    ) AS successful_windows,
    COUNT(*) FILTER (
        WHERE status = 'failed'
    ) AS failed_windows,
    COUNT(*) FILTER (
        WHERE status = 'running'
    ) AS unfinished_windows,
    COUNT(*) FILTER (
        WHERE status = 'missing'
    ) AS missing_windows,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE status = 'success'
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS completeness_percentage
FROM classified_windows;
