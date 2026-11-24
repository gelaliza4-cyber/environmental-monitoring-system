ALTER TABLE processing_batches
ADD COLUMN IF NOT EXISTS window_start TIMESTAMPTZ,
ADD COLUMN IF NOT EXISTS window_end TIMESTAMPTZ;

CREATE INDEX IF NOT EXISTS idx_monitoring_batch_window
ON processing_batches (window_start)
WHERE batch_type = 'monitoring';
