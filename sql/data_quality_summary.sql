-- Summarize sensor reporting quality by device

WITH reading_intervals AS (
    SELECT
        m.device,
        EXTRACT(EPOCH FROM (
            m.ts - LAG(m.ts) OVER (
                PARTITION BY m.device
                ORDER BY m.ts
            )
        )) AS gap_seconds
    FROM measurements m
),
gap_summary AS (
    SELECT
        device,
        ROUND(AVG(gap_seconds)::numeric, 2)
            AS average_interval_seconds,
        ROUND(MAX(gap_seconds)::numeric, 2)
            AS longest_gap_seconds,
        COUNT(*) FILTER (WHERE gap_seconds > 30)
            AS gaps_over_30_seconds
    FROM reading_intervals
    GROUP BY device
)
SELECT
    d.device,
    d.expected_interval_seconds,
    COUNT(m.id) AS total_measurements,
    g.average_interval_seconds,
    g.longest_gap_seconds,
    g.gaps_over_30_seconds
FROM devices d
LEFT JOIN measurements m
    ON d.device = m.device
LEFT JOIN gap_summary g
    ON d.device = g.device
GROUP BY
    d.device,
    d.expected_interval_seconds,
    g.average_interval_seconds,
    g.longest_gap_seconds,
    g.gaps_over_30_seconds
ORDER BY d.device;
