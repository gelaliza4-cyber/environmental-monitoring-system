import argparse
import uuid
from datetime import datetime

import psycopg

from import_data import DB_CONFIG
from process_monitoring import process_window, WINDOW_RANGE_SQL


def main():

    parser = argparse.ArgumentParser(
        description="Recover an unsuccessful monitoring window."
    )

    parser.add_argument("run_id")
    parser.add_argument("window_start")

    args = parser.parse_args()

    run_id = args.run_id
    window_start = datetime.fromisoformat(args.window_start)

    if window_start.tzinfo is None:
        raise ValueError("Timestamp must include a timezone.")

    if (
        window_start.minute % 5 != 0
        or window_start.second != 0
        or window_start.microsecond != 0
    ):
        raise ValueError("Timestamp must align with a five-minute window.")

    with psycopg.connect(**DB_CONFIG) as conn:

        with conn.cursor() as cur:

            # Validate the historical monitoring period
            cur.execute(WINDOW_RANGE_SQL)
            first_window, last_window = cur.fetchone()

            if (
                first_window is None
                or not first_window <= window_start <= last_window
            ):
                raise ValueError(
                    "Window is outside the historical monitoring period."
                )

            # Verify that the original monitoring run exists
            cur.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM processing_batches
                    WHERE batch_type = 'monitoring'
                      AND SPLIT_PART(batch_key, '_', 1) = %s
                )
                """,
                (run_id,)
            )

            if not cur.fetchone()[0]:
                raise ValueError("Monitoring run does not exist.")

            # Check whether the window was already successful
            cur.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM processing_batches
                    WHERE batch_type = 'monitoring'
                      AND SPLIT_PART(batch_key, '_', 1) = %s
                      AND window_start = %s
                      AND status = 'success'
                )
                """,
                (run_id, window_start)
            )

            if cur.fetchone()[0]:
                print("Window has already been processed successfully.")
                return

        # Generate a unique recovery attempt identifier
        recovery_id = f"recovery_{uuid.uuid4().hex}"

        print(f"Original monitoring run: {run_id}")
        print(f"Recovering window: {window_start}")

        inserted_count = process_window(
            conn,
            window_start,
            run_id,
            recovery_id
        )

        print("Monitoring window recovery completed.")
        print(f"Recovery batch key: {run_id}_{recovery_id}")
        print(f"New monitoring summaries: {inserted_count}")


if __name__ == "__main__":
    main()
