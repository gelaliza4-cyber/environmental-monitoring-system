
import csv
import math
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import psycopg


# Locate the CSV file
csv_path = Path(__file__).resolve().parent.parent / "data" / os.getenv(
    "CSV_FILE", "sample_sensor_data.csv"
)

# Database connection settings
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "environmental_db"),
    "user": os.getenv("DB_USER", "envuser"),
    "password": os.environ["DB_PASSWORD"],
}

BATCH_SIZE = 1000

INSERT_SQL = """
INSERT INTO measurements
    (ts, device, co, humidity, light, lpg, motion, smoke, temp)
VALUES
    (%s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (device, ts) DO NOTHING
"""


def convert_boolean(value):
    value = value.strip().lower()

    if value == "true":
        return True
    if value == "false":
        return False

    raise ValueError(f"Invalid boolean: {value}")


def prepare_record(row):
    timestamp = datetime.fromtimestamp(
        float(row["ts"]),
        tz=timezone.utc
    )

    device = row["device"].strip()

    if not device or len(device) > 100:
        raise ValueError("Invalid device identifier")

    co = float(row["co"])
    humidity = float(row["humidity"])
    lpg = float(row["lpg"])
    smoke = float(row["smoke"])
    temp = float(row["temp"])

    # Reject non-finite numerical values
    if not all(math.isfinite(value) for value in (
        co, humidity, lpg, smoke, temp
    )):
        raise ValueError("Non-finite numerical measurement")

    # Validate humidity
    if not 0 <= humidity <= 100:
        raise ValueError("Humidity must be between 0 and 100")

    return (
        timestamp,
        device,
        co,
        humidity,
        convert_boolean(row["light"]),
        lpg,
        convert_boolean(row["motion"]),
        smoke,
        temp,
    )



def process_batch(conn, batch, batch_number, run_id, rejected_count):
    batch_key = f"{run_id}_{batch_number}"
    processed_count = len(batch) + rejected_count

    # Record the start of this batch
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO processing_batches
                (batch_type, batch_key, status,
                 processed_count, rejected_count)
            VALUES ('import', %s, 'running', %s, %s)
            """,
            (
                batch_key,
                processed_count,
                rejected_count
            )
        )

    # Commit the start record separately
    conn.commit()

    try:
        with conn.cursor() as cur:

            # Insert the valid sensor measurements
            if batch:
                cur.executemany(INSERT_SQL, batch)
                inserted_count = cur.rowcount
            else:
                inserted_count = 0

            skipped_count = len(batch) - inserted_count

            # Record successful completion
            cur.execute(
                """
                UPDATE processing_batches
                SET status = 'success',
                    finished_at = clock_timestamp(),
                    inserted_count = %s,
                    skipped_count = %s
                WHERE batch_type = 'import'
                  AND batch_key = %s
                """,
                (
                    inserted_count,
                    skipped_count,
                    batch_key
                )
            )

        conn.commit()
        return inserted_count

    except Exception as error:

        # Undo uncommitted measurement inserts
        conn.rollback()

        # Record the failed batch
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE processing_batches
                SET status = 'failed',
                    finished_at = clock_timestamp(),
                    inserted_count = 0,
                    skipped_count = 0,
                    error_message = %s
                WHERE batch_type = 'import'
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
    processed = 0
    inserted = 0
    rejected = 0
    batch_rejected = 0
    batch = []
    batch_number = 0
    run_id = uuid.uuid4().hex

    with psycopg.connect(**DB_CONFIG) as conn:
        with open(csv_path, newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for row_number, row in enumerate(reader, start=2):
                try:
                    record = prepare_record(row)
                    batch.append(record)
                    processed += 1

                except (
                    ValueError,
                    KeyError,
                    TypeError,
                    OverflowError,
                    AttributeError,
                    OSError
                ) as error:
                    rejected += 1
                    batch_rejected += 1
                    print(f"Invalid row {row_number}: {error}")

                # Process batches of 1000 CSV records
                if len(batch) + batch_rejected >= BATCH_SIZE:
                    batch_number += 1
                    inserted += process_batch(
                        conn,
                        batch,
                        batch_number,
                        run_id,
                        batch_rejected
                    )
                    batch.clear()
                    batch_rejected = 0

            # Process the remaining records
            if batch or batch_rejected:
                batch_number += 1
                inserted += process_batch(
                    conn,
                    batch,
                    batch_number,
                    run_id,
                    batch_rejected
                )

    print("Import completed.")
    print(f"Import run ID: {run_id}")
    print(f"Total records processed: {processed + rejected}")
    print(f"Valid records processed: {processed}")
    print(f"Records inserted: {inserted}")
    print(f"Duplicate records skipped: {processed - inserted}")
    print(f"Invalid records skipped: {rejected}")
    print(f"Batches processed: {batch_number}")


if __name__ == "__main__":
    main()
