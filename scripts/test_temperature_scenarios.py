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
        25.0,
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
    [window(0, 24), window(5, 25)],
    []
)

# Test 2: Single elevated window
run_test(
    "Single elevated window",
    [window(0, 26), window(5, 24)],
    []
)

# Test 3: Event creation and closure
run_test(
    "Event creation and closure",
    [
        window(0, 26),
        window(5, 27),
        window(10, 28),
        window(15, 24)
    ],
    [expected_event(0, 15)]
)

# Test 4: Event remains open
run_test(
    "Open event",
    [window(0, 26), window(5, 27)],
    [expected_event(0)]
)

# Test 5: Insufficient readings interrupt confirmation
run_test(
    "Insufficient temperature readings",
    [
        window(0, 26),
        window(5, 27, 3),
        window(10, 28)
    ],
    []
)

# Test 6: Missing monitoring window
run_test(
    "Non-consecutive elevated windows",
    [window(0, 26), window(10, 27)],
    []
)

# Test 7: Unknown window cannot close an event
run_test(
    "Unknown window during active event",
    [
        window(0, 26),
        window(5, 27),
        window(10, 24, 3),
        window(15, 24)
    ],
    [expected_event(0, 15)]
)

# Test 8: Separate temperature events
run_test(
    "Multiple separate events",
    [
        window(0, 26),
        window(5, 27),
        window(10, 24),
        window(15, 26),
        window(20, 27),
        window(25, 24)
    ],
    [
        expected_event(0, 10),
        expected_event(15, 25)
    ]
)

print("All 8 temperature scenario tests passed.")
