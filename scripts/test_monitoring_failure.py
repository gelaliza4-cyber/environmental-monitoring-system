
import uuid
from datetime import datetime, timezone

import psycopg

import process_monitoring
from import_data import DB_CONFIG


run_id = uuid.uuid4().hex

# Select a historical monitoring window
window_start = datetime(
    2020, 7, 12, 0, 0,
    tzinfo=timezone.utc
)

# Preserve the original SQL statement
original_sql = process_monitoring.SUMMARY_SQL

# Simulate an invalid database operation
process_monitoring.SUMMARY_SQL = """
UPDATE monitoring_summaries
SET measurement_count = -1
WHERE window_start = %s
  AND window_end = %s
  AND window_start >= %s
  AND window_start < %s
"""

print(f"Monitoring failure test run ID: {run_id}")

try:
    with psycopg.connect(**DB_CONFIG) as conn:
        try:
            process_monitoring.process_window(
                conn,
                window_start,
                run_id,
                1
            )

        except psycopg.errors.CheckViolation as error:
            print(f"Expected database failure: {error}")
            print("Monitoring failure test passed.")

        else:
            raise AssertionError(
                "Expected database failure did not occur"
            )

finally:
    # Restore the original SQL statement
    process_monitoring.SUMMARY_SQL = original_sql
