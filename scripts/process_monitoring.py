
import uuid
from datetime import timedelta

import psycopg

from import_data import DB_CONFIG
from temperature_events import save_temperature_events


WINDOW_DURATION = timedelta(minutes=5)


WINDOW_RANGE_SQL = """
SELECT
    DATE_BIN(
        INTERVAL '5 minutes',
        MIN(ts),
        TIMESTAMPTZ '1970-01-01 00:00:00+00'
    ),
    DATE_BIN(
        INTERVAL '5 minutes',
        MAX(ts),
        TIMESTAMPTZ '1970-01-01 00:00:00+00'
    )
FROM measurements
"""

SUMMARY_SQL = """
INSERT INTO monitoring_summaries (
    device,
    window_start,
    window_end,
    measurement_count,
    temperature_reading_count,
    avg_temperature,
    avg_humidity,
    avg_co
)
SELECT
    d.device,
    %s,
    %s,
    COUNT(m.id),
    COUNT(m.temp),
    AVG(m.temp),
    AVG(m.humidity),
    AVG(m.co)
FROM devices d
LEFT JOIN measurements m
    ON d.device = m.device
    AND m.ts >= %s
    AND m.ts < %s
GROUP BY d.device
ON CONFLICT (device, window_start)
DO NOTHING
"""

def process_window(conn, window_start, run_id, batch_number):
    window_end = window_start + WINDOW_DURATION
    batch_key = f"{run_id}_{batch_number}"

    # Record the start of the monitoring batch
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO processing_batches (
                batch_type,
                batch_key,
                status,
                window_start,
                window_end
            )
            VALUES ('monitoring', %s, 'running', %s, %s)
            """,
            (
                batch_key,
                window_start,
                window_end
            )
        )

    conn.commit()

    try:
        with conn.cursor() as cur:

            # Determine the number of registered devices
            cur.execute("SELECT COUNT(*) FROM devices")
            processed_count = cur.fetchone()[0]

            # Calculate and store monitoring summaries
            cur.execute(
                SUMMARY_SQL,
                (
                    window_start,
                    window_end,
                    window_start,
                    window_end
                )
            )

            inserted_count = cur.rowcount
            skipped_count = processed_count - inserted_count

            # Record successful completion
            cur.execute(
                """
                UPDATE processing_batches
                SET status = 'success',
                    finished_at = clock_timestamp(),
                    processed_count = %s,
                    inserted_count = %s,
                    skipped_count = %s
                WHERE batch_type = 'monitoring'
                  AND batch_key = %s
                """,
                (
                    processed_count,
                    inserted_count,
                    skipped_count,
                    batch_key
                )
            )

        conn.commit()

        return inserted_count

    except Exception as error:

        # Undo uncommitted changes
        conn.rollback()

        # Record the failed monitoring batch
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE processing_batches
                SET status = 'failed',
                    finished_at = clock_timestamp(),
                    error_message = %s
                WHERE batch_type = 'monitoring'
                  AND batch_key = %s
                """,
                (
                    str(error),
                    batch_key
                )
            )

        conn.commit()

        raise


def main():
    print("Historical monitoring started.")

    run_id = uuid.uuid4().hex
    windows_processed = 0
    total_inserted = 0

    print(f"Monitoring run ID: {run_id}")

    with psycopg.connect(**DB_CONFIG) as conn:

        # Determine the historical monitoring period
        with conn.cursor() as cur:
            cur.execute(WINDOW_RANGE_SQL)
            first_window, last_window = cur.fetchone()

        if first_window is None:
            print("No measurements available.")
            return

        print(f"First monitoring window: {first_window}")
        print(f"Last monitoring window: {last_window}")

        current_window = first_window

        # Process each five-minute window chronologically
        while current_window <= last_window:

            batch_number = windows_processed + 1

            total_inserted += process_window(
                conn,
                current_window,
                run_id,
                batch_number
            )

            windows_processed += 1

            if windows_processed % 100 == 0:
                print(
                    f"Monitoring windows processed: "
                    f"{windows_processed}"
                )

            current_window += WINDOW_DURATION

        # Detect and store temperature events
        print("Evaluating temperature events.")

        detected_events, changed_events = save_temperature_events(conn)

        conn.commit()

    print("Historical monitoring completed.")
    print(f"Monitoring run ID: {run_id}")
    print(f"Monitoring windows processed: {windows_processed}")
    print(f"New monitoring summaries: {total_inserted}")
    print(f"Temperature events detected: {detected_events}")
    print(f"Temperature events inserted or updated: {changed_events}")


if __name__ == "__main__":
    main()
