from datetime import datetime, timedelta, timezone

from temperature_events import detect_temperature_events


BASE_TIME = datetime(
    2020, 7, 12, 0, 0,
    tzinfo=timezone.utc
)

DEVICE = "test_device"


def window(minutes, temperature, reading_count=50):
    return (
        DEVICE,
        BASE_TIME + timedelta(minutes=minutes),
        reading_count,
        temperature
    )


def expected_event(start_minutes, end_minutes=None):

    end_time = (
        BASE_TIME + timedelta(minutes=end_minutes)
        if end_minutes is not None
        else None
    )

    return (
        DEVICE,
        77.0,
        BASE_TIME + timedelta(minutes=start_minutes),
        end_time
    )


def run_test(name, summaries, expected):

    actual = detect_temperature_events(summaries)

    assert actual == expected, (
        f"{name} failed.\n"
        f"Expected: {expected}\n"
        f"Actual: {actual}"
    )

    print(f"PASS: {name}")


# Test 1: Normal temperatures
run_test(
    "Normal temperatures",
    [window(0, 75.2), window(5, 77.0)],
    []
)

# Test 2: Single elevated window
run_test(
    "Single elevated window",
    [window(0, 78.8), window(5, 75.2)],
    []
)

# Test 3: Event creation and closure
run_test(
    "Event creation and closure",
    [
        window(0, 78.8),
        window(5, 80.6),
        window(10, 82.4),
        window(15, 75.2)
    ],
    [expected_event(0, 15)]
)

# Test 4: Event remains open
run_test(
    "Open event",
    [window(0, 78.8), window(5, 80.6)],
    [expected_event(0)]
)

# Test 5: Insufficient readings interrupt confirmation
run_test(
    "Insufficient temperature readings",
    [
        window(0, 78.8),
        window(5, 80.6, 3),
        window(10, 82.4)
    ],
    []
)

# Test 6: Missing monitoring window
run_test(
    "Non-consecutive elevated windows",
    [window(0, 78.8), window(10, 80.6)],
    []
)

# Test 7: Unknown window cannot close an event
run_test(
    "Unknown window during active event",
    [
        window(0, 78.8),
        window(5, 80.6),
        window(10, 75.2, 3),
        window(15, 75.2)
    ],
    [expected_event(0, 15)]
)

# Test 8: Separate temperature events
run_test(
    "Multiple separate events",
    [
        window(0, 78.8),
        window(5, 80.6),
        window(10, 75.2),
        window(15, 78.8),
        window(20, 80.6),
        window(25, 75.2)
    ],
    [
        expected_event(0, 10),
        expected_event(15, 25)
    ]
)

print("All 8 temperature scenario tests passed.")
