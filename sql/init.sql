
-- 1. Sensor measurements

CREATE TABLE IF NOT EXISTS measurements (
    id BIGSERIAL PRIMARY KEY,
    ts TIMESTAMPTZ NOT NULL,
    device VARCHAR(100) NOT NULL,
    co DOUBLE PRECISION,
    humidity DOUBLE PRECISION,
    light BOOLEAN,
    lpg DOUBLE PRECISION,
    motion BOOLEAN,
    smoke DOUBLE PRECISION,
    temp DOUBLE PRECISION,

    CONSTRAINT unique_device_timestamp UNIQUE (device, ts),
    CONSTRAINT valid_humidity CHECK (
        humidity IS NULL OR
        (humidity >= 0 AND humidity <= 100)
    )
);

CREATE INDEX IF NOT EXISTS idx_measurements_device_ts
ON measurements (device, ts);


-- 2. Registered monitoring devices

CREATE TABLE IF NOT EXISTS devices (
    device VARCHAR(100) PRIMARY KEY,
    expected_interval_seconds INTEGER NOT NULL DEFAULT 5
        CHECK (expected_interval_seconds > 0)
);

INSERT INTO devices (
    device,
    expected_interval_seconds
)
VALUES
    ('00:0f:00:70:91:0a', 6),
    ('1c:bf:ce:15:ec:4d', 7),
    ('b8:27:eb:bf:9d:51', 4)
ON CONFLICT (device) DO NOTHING;


-- 3. Import and monitoring batch tracking

CREATE TABLE IF NOT EXISTS processing_batches (
    id BIGSERIAL PRIMARY KEY,

    batch_type VARCHAR(20) NOT NULL
        CHECK (batch_type IN ('import', 'monitoring')),

    batch_key VARCHAR(200) NOT NULL,

    status VARCHAR(20) NOT NULL
        CHECK (status IN ('running', 'success', 'failed')),

    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,

    processed_count INTEGER NOT NULL DEFAULT 0,
    inserted_count INTEGER NOT NULL DEFAULT 0,
    skipped_count INTEGER NOT NULL DEFAULT 0,
    rejected_count INTEGER NOT NULL DEFAULT 0,

    error_message TEXT,

    window_start TIMESTAMPTZ,
    window_end TIMESTAMPTZ,

    UNIQUE (batch_type, batch_key)
);

CREATE INDEX IF NOT EXISTS idx_processing_batches_status
ON processing_batches (status, started_at);

CREATE INDEX IF NOT EXISTS idx_monitoring_batch_window
ON processing_batches (window_start)
WHERE batch_type = 'monitoring';


-- 4. Five-minute monitoring summaries

CREATE TABLE IF NOT EXISTS monitoring_summaries (
    id BIGSERIAL PRIMARY KEY,

    device VARCHAR(100) NOT NULL
        REFERENCES devices(device),

    window_start TIMESTAMPTZ NOT NULL,
    window_end TIMESTAMPTZ NOT NULL,

    measurement_count INTEGER NOT NULL,
    temperature_reading_count INTEGER,

    avg_temperature DOUBLE PRECISION,
    avg_humidity DOUBLE PRECISION,
    avg_co DOUBLE PRECISION,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT unique_device_window
        UNIQUE (device, window_start),

    CONSTRAINT valid_monitoring_window CHECK (
        window_end = window_start + INTERVAL '5 minutes'
    ),

    CONSTRAINT valid_measurement_count CHECK (
        measurement_count >= 0
    ),

    CHECK (
        temperature_reading_count >= 0
        AND temperature_reading_count <= measurement_count
    )
);


-- 5. Environmental threshold events

CREATE TABLE IF NOT EXISTS threshold_events (
    id BIGSERIAL PRIMARY KEY,

    device VARCHAR(100) NOT NULL
        REFERENCES devices(device),

    measurement_type VARCHAR(30) NOT NULL,
    threshold_value DOUBLE PRECISION NOT NULL,

    started_at TIMESTAMPTZ NOT NULL,
    ended_at TIMESTAMPTZ,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CHECK (
        ended_at IS NULL OR ended_at >= started_at
    )
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_open_threshold_events
ON threshold_events (device, measurement_type)
WHERE ended_at IS NULL;

CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_temperature_event_start
ON threshold_events (
    device,
    measurement_type,
    started_at
);
