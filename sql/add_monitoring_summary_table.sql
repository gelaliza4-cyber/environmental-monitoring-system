CREATE TABLE IF NOT EXISTS monitoring_summaries (
    id BIGSERIAL PRIMARY KEY,
    device VARCHAR(100) NOT NULL REFERENCES devices(device),
    window_start TIMESTAMPTZ NOT NULL,
    window_end TIMESTAMPTZ NOT NULL,
    measurement_count INTEGER NOT NULL,
    avg_temperature DOUBLE PRECISION,
    avg_humidity DOUBLE PRECISION,
    avg_co DOUBLE PRECISION,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT unique_device_window
        UNIQUE (device, window_start),

    CONSTRAINT valid_monitoring_window
        CHECK (
            window_end = window_start + INTERVAL '5 minutes'
        ),

    CONSTRAINT valid_measurement_count
        CHECK (measurement_count >= 0)
);
