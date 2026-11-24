ALTER TABLE monitoring_summaries
ADD COLUMN IF NOT EXISTS temperature_reading_count INTEGER
CHECK (
    temperature_reading_count >= 0
    AND temperature_reading_count <= measurement_count
);

WITH temperature_counts AS (
    SELECT
        device,
        DATE_BIN(
            INTERVAL '5 minutes',
            ts,
            TIMESTAMPTZ '1970-01-01 00:00:00+00'
        ) AS window_start,
        COUNT(temp) AS valid_temperature_count
    FROM measurements
    GROUP BY device, window_start
)
UPDATE monitoring_summaries s
SET temperature_reading_count = t.valid_temperature_count
FROM temperature_counts t
WHERE s.device = t.device
  AND s.window_start = t.window_start;

UPDATE monitoring_summaries
SET temperature_reading_count = 0
WHERE measurement_count = 0;
