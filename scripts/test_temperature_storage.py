from datetime import datetime, timedelta, timezone

import psycopg

from import_data import DB_CONFIG
from temperature_events import save_temperature_events


BASE_TIME = datetime(
    2020, 7, 12, 0, 0,
    tzinfo=timezone.utc
)

DEVICE = "test_device"


def insert_summary(conn, minutes, temperature):

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO monitoring_summaries (
                device,
                window_start,
                temperature_reading_count,
                avg_temperature
            )
            VALUES (%s, %s, %s, %s)
            """,
            (
                DEVICE,
                BASE_TIME + timedelta(minutes=minutes),
                50,
                temperature
            )
        )


with psycopg.connect(**DB_CONFIG) as conn:

    # Create isolated temporary tables
    with conn.cursor() as cur:

        cur.execute(
            """
            CREATE TEMP TABLE monitoring_summaries (
                device VARCHAR(100),
                window_start TIMESTAMPTZ,
                temperature_reading_count INTEGER,
                avg_temperature DOUBLE PRECISION
            )
            """
        )

        cur.execute(
            """
            CREATE TEMP TABLE threshold_events (
                device VARCHAR(100),
                measurement_type VARCHAR(30),
                threshold_value DOUBLE PRECISION,
                started_at TIMESTAMPTZ,
                ended_at TIMESTAMPTZ,
                UNIQUE (
                    device,
                    measurement_type,
                    started_at
                )
            )
            """
        )

        cur.execute(
            """
            CREATE UNIQUE INDEX test_open_events
            ON threshold_events (device, measurement_type)
            WHERE ended_at IS NULL
            """
        )

    # Test 1: Insert a new open event
    insert_summary(conn, 0, 78.8)
    insert_summary(conn, 5, 80.6)

    detected, changed = save_temperature_events(conn)

    assert detected == 1
    assert changed == 1

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT started_at, ended_at
            FROM threshold_events
            """
        )

        assert cur.fetchall() == [(BASE_TIME, None)]

    print("PASS: New open event inserted")

    # Test 2: Prevent duplicate open events
    detected, changed = save_temperature_events(conn)

    assert detected == 1
    assert changed == 0

    print("PASS: Duplicate open event prevented")

    # Test 3: Close the existing event
    insert_summary(conn, 10, 75.2)

    detected, changed = save_temperature_events(conn)

    assert detected == 1
    assert changed == 1

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT started_at, ended_at
            FROM threshold_events
            """
        )

        assert cur.fetchall() == [
            (BASE_TIME, BASE_TIME + timedelta(minutes=10))
        ]

    print("PASS: Existing event successfully closed")

    # Test 4: Prevent duplicate closed events
    detected, changed = save_temperature_events(conn)

    assert detected == 1
    assert changed == 0

    print("PASS: Duplicate closed event prevented")

    # Test 5: Verify final event count
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM threshold_events")
        assert cur.fetchone()[0] == 1

    print("PASS: Final event count is correct")

print("All 5 temperature storage tests passed.")
