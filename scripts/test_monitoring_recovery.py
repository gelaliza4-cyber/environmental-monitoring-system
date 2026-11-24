import uuid
from datetime import datetime, timezone

import psycopg

from import_data import DB_CONFIG
from process_monitoring import process_window


run_id = uuid.uuid4().hex

# Reprocess the same historical window that failed
window_start = datetime(
    2020, 7, 12, 0, 0,
    tzinfo=timezone.utc
)

print(f"Monitoring recovery test run ID: {run_id}")

with psycopg.connect(**DB_CONFIG) as conn:

    inserted_count = process_window(
        conn,
        window_start,
        run_id,
        1
    )

    assert inserted_count == 0, (
        "Unexpected duplicate summaries were inserted"
    )

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT status, processed_count,
                   inserted_count, skipped_count
            FROM processing_batches
            WHERE batch_type = 'monitoring'
              AND batch_key = %s
            """,
            (f"{run_id}_1",)
        )

        result = cur.fetchone()

    assert result == ("success", 3, 0, 3), (
        f"Unexpected batch results: {result}"
    )

print("Monitoring recovery test passed.")
print(f"Reprocessed window: {window_start}")
print("Processed summaries: 3")
print("New summaries inserted: 0")
print("Existing summaries skipped: 3")
