-- Registered sensors and their expected reporting frequency
CREATE TABLE IF NOT EXISTS devices (
    device VARCHAR(100) PRIMARY KEY,
    expected_interval_seconds INTEGER NOT NULL DEFAULT 5
        CHECK (expected_interval_seconds > 0)
);

-- Import and monitoring processing history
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
    UNIQUE (batch_type, batch_key)
);

-- Sustained environmental threshold exceedances
CREATE TABLE IF NOT EXISTS threshold_events (
    id BIGSERIAL PRIMARY KEY,
    device VARCHAR(100) NOT NULL
        REFERENCES devices(device),
    measurement_type VARCHAR(30) NOT NULL,
    threshold_value DOUBLE PRECISION NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    ended_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (ended_at IS NULL OR ended_at >= started_at)
);

-- Prevent multiple open events for the same device and variable
CREATE UNIQUE INDEX IF NOT EXISTS idx_open_threshold_events
ON threshold_events (device, measurement_type)
WHERE ended_at IS NULL;

-- Improve retrieval of processing history
CREATE INDEX IF NOT EXISTS idx_processing_batches_status
ON processing_batches (status, started_at);
