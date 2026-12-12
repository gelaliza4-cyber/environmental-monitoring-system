# Environmental Monitoring System

## Project Overview

This project uses Python and PostgreSQL to collect, validate, store, and analyze environmental sensor data. The aim is to simulate a municipal monitoring system that helps environmental officers identify unusual environmental conditions. System administrators can use the same system to check data quality, verify processing completeness, and investigate unsuccessful processing attempts.

The system uses historical sensor data to simulate monitoring in consecutive five-minute intervals rather than collecting measurements from live sensors.

## User Types and Expectations

The system is designed for two groups of users, each with different responsibilities and expectations.

### Municipal Environmental Officer

Municipal environmental officers are responsible for monitoring environmental conditions in public spaces and identifying recurring environmental problems. They need reliable information that is easy to interpret when deciding whether further investigation is necessary.

- **Input:** Device ID and a period of interest.
- **Expected output:** Environmental summaries and threshold events containing the device ID and relevant timestamps.
- **Typical usage:** Review environmental summaries and threshold events to determine whether further investigation or measures such as adding shade or vegetation should be considered.
- **Reliability expectations:** Missing data could cause temperature events to go undetected, whereas incorrect data could lead to unnecessary investigations. Periods with insufficient readings should be classified as unknown rather than normal, and ongoing conditions should be grouped into a single event.
- **Technical knowledge:** Environmental monitoring knowledge. In an operational system, officers should be able to access the results without programming knowledge.

### System Administrator

System administrators are responsible for ensuring that sensor measurements are collected, stored, and processed reliably. To carry out these responsibilities, administrators need enough information to identify missing sensor readings and investigate processing failures.

- **Input:** CSV dataset, processing run ID, device ID, and timestamps of monitoring windows requiring recovery.
- **Expected output:** Batch-status and data-quality reports, including record counts, error messages, processing completeness, and unusually long gaps between measurements.
- **Typical usage:** Execute data imports and monitoring processes, identify missing, failed, or unfinished batches, investigate potential sensor communication problems, and manually reprocess failed or missing monitoring windows.
- **Reliability expectations:** Processing failures should be identifiable, reprocessing should not create duplicate records, and successful recovery should be verifiable through batch statuses and processing completeness checks.
- **Technical knowledge:** Familiarity with Docker, SQL, and command-line tools.

The current prototype provides environmental summaries, threshold events, and processing and data-quality reports through SQL queries and terminal commands. In an operational system, these results could be made accessible through user-specific interfaces.

## Dataset

**Source:** [Environmental Sensor Telemetry Data - Kaggle](https://www.kaggle.com/datasets/garystafford/environmental-sensor-data-132k)

**License:** CC0: Public Domain

The dataset contains 405,184 records from three devices, including:

- Timestamp
- Device identifier
- Temperature (documented as Fahrenheit, °F)
- Humidity
- Carbon monoxide (CO)
- Liquefied petroleum gas (LPG)
- Smoke
- Light
- Motion

After excluding 13 duplicate device/timestamp combinations, 405,171 unique measurements were stored in PostgreSQL.

The original dataset is not included in the GitHub repository. Download the dataset from Kaggle and place the CSV file in the following location:

`data/iot_telemetry_data.csv`

## Tools Used

- **Python:** Performs data validation, batch processing, monitoring, threshold-event detection, and recovery.
- **PostgreSQL 17:** Stores measurements, monitoring summaries, processing records, device information, and threshold events.
- **SQL:** Supports data aggregation, data quality analysis, and monitoring completeness reporting.
- **Docker Compose:** Provides a reproducible environment for the database and Python processing scripts.
- **Git and GitHub:** Support version control and project documentation.

## System Architecture

The system consists of the following processing stages:

1. Historical CSV dataset
2. Python data validation and batch processing
3. PostgreSQL measurement storage
4. Five-minute monitoring summary generation
5. Temperature threshold-event detection
6. Data quality and processing completeness reporting
7. Manual recovery of unsuccessful monitoring windows

## Database Structure

The database contains five main tables:

| Table | Purpose |
|---|---|
| measurements | Stores individual environmental sensor measurements. |
| devices | Stores registered devices and their estimated measurement intervals. |
| processing_batches | Records import and monitoring processing attempts, statuses, counts, and error messages. |
| monitoring_summaries | Stores aggregated environmental measurements for each device and five-minute window. |
| threshold_events | Stores detected temperature events, including their start and end times. |

Database constraints and unique indexes are used to prevent duplicate records and maintain data integrity.

The database structure and device registrations are automatically initialized when a new PostgreSQL database is created.

## Installation and Configuration

### Prerequisites

- Docker with Docker Compose
- Git
- The original Kaggle dataset

Docker provides a consistent environment for running the system on different operating systems, including Windows, Linux, and macOS.

### Setup

1. Clone the GitHub repository or download the project files.
2. Download the dataset from Kaggle.
3. Place the CSV file in `data/iot_telemetry_data.csv`.
4. Open a terminal in the project folder.
5. Create a copy of the `.env.example` file and name it `.env`.

**Windows (PowerShell):**

```powershell
Copy-Item .env.example .env
```

**Linux and macOS:**

```bash
cp .env.example .env
```

6. Open the `.env` file and replace the placeholder password with a password of your choice.
7. Make sure Docker is running.
8. Start the PostgreSQL database:

```shell
docker compose up -d database
```

9. Check whether the database container is running and has a healthy status:

```shell
docker compose ps
```

The `.env.example` file provides a configuration template containing a placeholder password. The actual database password must be configured in the `.env` file, which is excluded from Git and should not be uploaded to GitHub.

The PostgreSQL database and Python processing containers communicate through the internal Docker Compose network. The database port is not published to the host computer, as direct access from the host is not required. Database queries can be executed through the PostgreSQL container using the commands provided in this README.

The database password is applied when PostgreSQL is initialized for the first time. Changing the password in the `.env` file afterwards does not automatically change the password of an existing PostgreSQL database.

**Note:** The system was developed and tested on Windows. Commands for Linux and macOS are also provided, but the system has not yet been tested on these operating systems.

## Simulated Operational Scenario

The prototype uses environmental sensor measurements collected between 12 and 20 July 2020. These historical measurements demonstrate how the system could be used for municipal environmental monitoring.

For the examples below, 12 July 2020 at 07:00 UTC is treated as the current time. The original measurement timestamps are retained, but the data is interpreted as if it had recently been collected.

The environmental officer reviews environmental conditions and temperature threshold events during the preceding hour, from 06:00 to 07:00 UTC. During the same period, the system administrator verifies measurement availability, investigates potential sensor measurement gaps, and checks monitoring completeness.

Although the entire historical dataset is imported and processed beforehand, the queries for each scenario focus on the relevant historical period. This approximates the information that would have been available at the simulated current time. Full-dataset reports are retained for technical validation and administrative purposes.

The scenarios use actual measurements and data-quality observations from the dataset. Controlled test scenarios are used separately to demonstrate functionality that cannot be observed directly in the historical measurements, such as temperature threshold-event detection and recovery from processing failures.

## Environmental Officer User Guide

### Operational Scenario

At 07:00 UTC on 12 July 2020, a municipal environmental officer reviews the conditions recorded during the previous hour to determine whether any temperature-related issues require further investigation.

The officer selects device `1c:bf:ce:15:ec:4d` and the monitoring period from 06:00 to 07:00 UTC.

Before executing the following commands, the system administrator must have imported the dataset and executed the monitoring pipeline. The database container must also be running.

Open a terminal in the project folder before running the commands below.

### 1. View Available Devices

Retrieve the IDs of the available monitoring devices:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT device FROM devices ORDER BY device;"
```

**Expected result:**

| Device ID |
|---|
| 00:0f:00:70:91:0a |
| 1c:bf:ce:15:ec:4d |
| b8:27:eb:bf:9d:51 |

As the dataset does not contain geographical information, device IDs are used to represent simulated municipal sensors.

For the remainder of this example, the officer uses device `1c:bf:ce:15:ec:4d`.

### 2. View Environmental Summaries

Retrieve the five-minute environmental summaries for the selected device between 06:00 and 07:00 UTC:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT window_start, window_end, measurement_count, temperature_reading_count, ROUND(avg_temperature::numeric, 2) AS avg_temperature, ROUND(avg_humidity::numeric, 2) AS avg_humidity, ROUND(avg_co::numeric, 4) AS avg_co FROM monitoring_summaries WHERE device = '1c:bf:ce:15:ec:4d' AND window_start >= '2020-07-12 06:00:00+00' AND window_start < '2020-07-12 07:00:00+00' ORDER BY window_start;"
```

The results include the number of measurements and the average temperature, humidity, and carbon monoxide values for each five-minute window.

**Expected results:**

| Indicator | Result |
|---|---:|
| Expected monitoring summaries | 12 |
| Available monitoring summaries | 12 |
| Total measurements | 451 |
| Minimum five-minute average temperature | 24.81°F |
| Maximum five-minute average temperature | 25.42°F |
| Minimum five-minute average humidity | 74.35% |
| Maximum five-minute average humidity | 75.89% |
| Minimum five-minute average CO | 0.0040 |
| Maximum five-minute average CO | 0.0041 |

**Interpretation:**

The query returns all 12 expected monitoring summaries, allowing the officer to review conditions throughout the selected hour.

Although all expected monitoring summaries are available, this does not necessarily mean that every expected sensor measurement was received.

If fewer than 12 summaries are returned, contact the system administrator to investigate whether measurements or processing results are missing.

To retrieve summaries for another device or historical period, change the device ID and timestamps in the query.

### 3. View Temperature Threshold Events

Check whether any temperature threshold events occurred during or overlapped the selected hour:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT device, threshold_value, started_at, ended_at, CASE WHEN ended_at IS NULL OR ended_at > '2020-07-12 07:00:00+00' THEN 'Open' ELSE 'Closed' END AS event_status FROM threshold_events WHERE device = '1c:bf:ce:15:ec:4d' AND started_at < '2020-07-12 07:00:00+00' AND (ended_at IS NULL OR ended_at > '2020-07-12 06:00:00+00') ORDER BY started_at;"
```

**Expected result:**

The query returns zero rows because no temperature threshold events were detected for the selected device and period.

If events are available, the results identify the affected device, threshold value, event start and end timestamps, and event status.

An event that started before the selected period is also displayed if it overlaps that period.

The event status is evaluated relative to the simulated current time. Since the entire dataset has already been processed, the query does not fully reproduce when event information would become available in a live monitoring system.

**Interpretation:**

No temperature threshold events were detected during the selected period. However, an empty result alone does not show whether sufficient measurements were available. The officer should also check the temperature conditions in each monitoring window.

### 4. Review Temperature Conditions

Use the following query to distinguish between normal temperatures, elevated temperatures, and periods with insufficient readings.

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT window_start, temperature_reading_count, ROUND(avg_temperature::numeric, 2) AS avg_temperature, CASE WHEN temperature_reading_count IS NULL OR temperature_reading_count < 10 OR avg_temperature IS NULL THEN 'Unknown' WHEN avg_temperature > 77 THEN 'Elevated' ELSE 'Normal' END AS temperature_status FROM monitoring_summaries WHERE device = '1c:bf:ce:15:ec:4d' AND window_start >= '2020-07-12 06:00:00+00' AND window_start < '2020-07-12 07:00:00+00' ORDER BY window_start;"
```

| Status | Meaning | Recommended action |
|---|---|---|
| Normal | The average temperature is 77°F (25°C) or below, with sufficient readings. | Continue routine monitoring. |
| Elevated | The average temperature exceeds 77°F (25°C), with sufficient readings. | Review subsequent windows and check for confirmed threshold events. |
| Unknown | Insufficient temperature readings are available to evaluate the window. | Contact the system administrator to investigate data availability. |

An elevated window does not necessarily represent a confirmed threshold event. Two consecutive elevated windows are required to confirm an event.

**Expected results:**

| Indicator | Result |
|---|---:|
| Normal windows | 12 |
| Elevated windows | 0 |
| Unknown windows | 0 |
| Minimum temperature readings per window | 33 |
| Maximum temperature readings per window | 44 |
| Required temperature readings per window | 10 |

All 12 monitoring windows contain sufficient temperature readings and are classified as Normal under the configured monitoring rules.

### 5. Operational Decision

The results for the selected device and period show that:

- All 12 expected monitoring summaries are available.
- All monitoring windows contain sufficient temperature readings.
- No monitoring windows exceed the configured temperature threshold.
- No temperature threshold events were detected.

Under the monitoring rules used in this prototype, there is no indication that a temperature-related condition requires further investigation during the selected period. The officer can continue routine monitoring.

This conclusion applies only to the configured temperature threshold and the available measurements. It does not establish that all environmental conditions are safe.

The temperature threshold is illustrative and does not represent an official environmental safety standard. Temperature units follow the original dataset documentation, although the actual measurement unit and sensor accuracy could not be independently verified.

Humidity and carbon monoxide averages are available for review, but automated threshold-event detection for these parameters is not implemented in the current prototype.

Separate controlled tests demonstrate temperature-event detection and closure when elevated temperature conditions occur.

All timestamps are expressed in UTC.

## System Administrator User Guide

System administrators are responsible for importing sensor measurements, executing the monitoring pipeline, monitoring data quality, and identifying and recovering unsuccessful processing attempts.

Before executing the following commands, complete the Installation and Configuration steps and ensure that the database container is running.

### 1. Data Ingestion

Run the data importer:

```shell
docker compose run --build --rm importer python scripts/import_data.py
```

The importer processes the CSV dataset in batches of 1,000 records.

Before insertion, records are validated to identify invalid timestamps, device identifiers, numerical values, Boolean values, and humidity measurements outside the accepted range.

Invalid records are rejected, while duplicate device/timestamp combinations are skipped.

Each processing batch is recorded with a status of `running`, `success`, or `failed`. If a database error occurs during batch processing, the transaction is rolled back and the error is recorded.

To verify the number of stored measurements:

```shell
docker compose exec database psql -U envuser -d environmental_db -c "SELECT COUNT(*) FROM measurements;"
```

After importing the original dataset, the expected number of stored measurements is 405,171.

### 2. Import Batch Status and Error Handling

Retrieve the ten most recent import batches:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT batch_key, status, processed_count, inserted_count, skipped_count, rejected_count, error_message FROM processing_batches WHERE batch_type = 'import' ORDER BY started_at DESC LIMIT 10;"
```

The results allow administrators to review the number of processed, inserted, skipped, and rejected records, as well as any recorded error messages.

To check for failed or unfinished import batches:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT batch_key, status, started_at, finished_at, processed_count, error_message FROM processing_batches WHERE batch_type = 'import' AND status IN ('failed', 'running') ORDER BY started_at DESC;"
```

| Status | Meaning | Administrator action |
|---|---|---|
| Success | Batch processing was completed successfully. | Review rejected and skipped records if necessary. |
| Failed | An error occurred during batch processing. | Review the error message, resolve the cause, and rerun the import. |
| Running | Processing started but has not been recorded as completed. | Determine whether processing is still active or was interrupted. |

The administrator can rerun the importer without creating duplicate measurements.

Previous failure records are retained even after a subsequent import succeeds. A historical failure does not necessarily mean that the problem is still unresolved.

A successful import batch does not guarantee that all expected sensor measurements were received. Sensor data quality must be evaluated separately.

### 3. Sensor Data Quality

The measurement intervals of the three devices were analyzed using the timestamps of consecutive measurements.

| Device | Average interval | Estimated expected interval |
|---|---:|---:|
| 00:0f:00:70:91:0a | 6.18 seconds | 6 seconds |
| 1c:bf:ce:15:ec:4d | 6.53 seconds | 7 seconds |
| b8:27:eb:bf:9d:51 | 3.69 seconds | 4 seconds |

The expected intervals were estimated from the historical measurements rather than taken from manufacturer specifications.

Measurement gaps exceeding 30 seconds are identified for further investigation.

To execute the data quality summary, first copy the SQL file into the database container:

```shell
docker compose cp sql/data_quality_summary.sql database:/tmp/data_quality_summary.sql
```

Run the SQL file:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -v ON_ERROR_STOP=1 -f /tmp/data_quality_summary.sql
```

The report displays the total number of measurements, expected and average reporting intervals, longest measurement gap, and number of gaps exceeding 30 seconds for each device.

To identify individual measurement gaps:

```shell
docker compose cp sql/check_sensor_gaps.sql database:/tmp/check_sensor_gaps.sql
```

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -v ON_ERROR_STOP=1 -f /tmp/check_sensor_gaps.sql
```

The results identify the affected device, timestamps of consecutive measurements, duration of the gap, and estimated expected reporting interval.

For the original dataset, 27 gaps exceeding 30 seconds were identified.

In an operational system, administrators could use these results to investigate potential sensor communication problems. However, the identified gaps do not establish the exact number of missing measurements or confirm that a sensor malfunctioned.

### 4. Historical Monitoring Pipeline

Run the monitoring pipeline:

```shell
docker compose run --rm importer python scripts/process_monitoring.py
```

The historical monitoring period is divided into consecutive five-minute windows.

For each device and window, the system calculates and stores:

- Total number of measurements
- Number of available temperature readings
- Average temperature
- Average humidity
- Average carbon monoxide values

Each monitoring window is recorded as a separate processing batch.

Unique device/window combinations prevent duplicate monitoring summaries during repeated execution.

After processing the monitoring windows, the pipeline evaluates temperature threshold events and stores the results in the database.

Each execution generates a unique monitoring run ID, which is displayed in the terminal and can be used to verify processing completeness.

### 5. Monitoring Completeness

The system compares the expected historical monitoring windows with the processing records associated with the selected run.

To retrieve the ten most recent monitoring runs:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT split_part(batch_key, '_', 1) AS run_id, MIN(started_at) AS run_started_at, COUNT(*) AS batch_records FROM processing_batches WHERE batch_type = 'monitoring' GROUP BY split_part(batch_key, '_', 1) ORDER BY run_started_at DESC LIMIT 10;"
```

The batch count represents the number of recorded processing attempts, not the number of successfully processed windows. Recovery attempts may create additional batch records.

Monitoring windows are classified as:

| Status | Meaning |
|---|---|
| Successful | At least one successful processing attempt exists. |
| Failed | A failed attempt exists without a successful or unfinished attempt. |
| Unfinished | A running attempt exists without a successful attempt. |
| Missing | No processing attempt exists for the expected window. |

To check monitoring completeness, copy the SQL file into the database container:

```shell
docker compose cp sql/check_monitoring_completeness.sql database:/tmp/check_monitoring_completeness.sql
```

Run the SQL file using an existing monitoring run ID:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -v ON_ERROR_STOP=1 -v run_id=YOUR_RUN_ID -f /tmp/check_monitoring_completeness.sql
```

Replace `YOUR_RUN_ID` with an actual run ID retrieved using the previous query.

For the original dataset, a complete monitoring run contains 2,305 successfully processed windows and achieves 100% processing completeness.

If the completeness percentage is below 100%, the administrator should identify which windows were not successfully processed.

To identify incomplete monitoring windows:

```shell
docker compose cp sql/check_incomplete_windows.sql database:/tmp/check_incomplete_windows.sql
```

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -v ON_ERROR_STOP=1 -v run_id=YOUR_RUN_ID -f /tmp/check_incomplete_windows.sql
```

Replace `YOUR_RUN_ID` with the selected monitoring run ID.

The query displays the first 20 incomplete windows, including their start time, end time, and processing status.

| Status | Administrator action |
|---|---|
| Failed | Investigate the processing error before recovering the window. |
| Missing | Determine why the window was not processed and execute recovery. |
| Unfinished | Verify whether processing is still active before considering recovery. |
| No results | All expected windows for the selected run were successfully processed. |

Monitoring completeness refers to the processing of expected five-minute windows and is separate from the completeness of individual sensor measurements.

### 6. Monitoring Window Recovery

An administrator can manually recover a failed or previously unprocessed monitoring window.

Use the monitoring completeness report to identify an incomplete run and the incomplete windows report to determine which window requires recovery.

The following command provides an example of recovering a monitoring window:

```shell
docker compose run --rm importer python scripts/recover_monitoring_window.py YOUR_RUN_ID "2020-07-12T00:10:00+00:00"
```

Before executing the command, replace `YOUR_RUN_ID` with an existing monitoring run ID and replace the example timestamp with the start time of the window requiring recovery.

The recovery script:

- Validates the monitoring run ID.
- Requires a timestamp containing a timezone.
- Verifies five-minute window alignment.
- Verifies that the window is within the historical monitoring period.
- Prevents unnecessary recovery of already successful windows.
- Records the recovery attempt under the original monitoring run.
- Preserves previous failure records.
- Prevents duplicate monitoring summaries.

If monitoring summaries for the selected window already exist from a previous run, no additional summaries are inserted.

After recovery, execute the monitoring completeness report again using the same monitoring run ID to verify the updated processing status.

#### Example 1: Recovery of a Missing Monitoring Window

During testing, an incomplete monitoring run contained two successfully processed windows and 2,303 missing windows.

After recovering one missing window, the following results were obtained:

| Indicator | Before recovery | After recovery |
|---|---:|---:|
| Expected windows | 2,305 | 2,305 |
| Successful windows | 2 | 3 |
| Failed windows | 0 | 0 |
| Unfinished windows | 0 | 0 |
| Missing windows | 2,303 | 2,302 |
| Processing completeness | 0.09% | 0.13% |

The increase from two to three successful windows confirms that the recovery attempt was recorded under the original monitoring run.

The remaining missing windows were expected because the run was deliberately created for testing purposes.

#### Example 2: Recovery of a Failed Monitoring Window

A database constraint violation was deliberately introduced in a separate test environment to verify how the system handles unsuccessful monitoring operations. The failed processing attempt was recorded in the database, and the transaction was rolled back.

After resolving the simulated failure, the affected monitoring window was reprocessed using the recovery script and the original monitoring run ID.

| Indicator | Before recovery (derived) | After recovery |
|---|---:|---:|
| Expected windows | 2,305 | 2,305 |
| Successful windows | 0 | 1 |
| Failed windows | 1 | 0 |
| Unfinished windows | 0 | 0 |
| Missing windows | 2,304 | 2,304 |
| Processing completeness | 0.00% | 0.04% |

The recovery attempt processed three monitoring summaries. As the summaries already existed from an earlier monitoring run, no additional summaries were inserted.

The original failure record remained available in the processing history, while a separate successful recovery record was created under the same monitoring run ID.

The completeness report subsequently classified the recovered window as successful. The remaining missing windows were expected because the test run was deliberately restricted to a single monitoring window.

This test demonstrates that a failed monitoring operation can be recovered without creating duplicate summaries or removing information about the original failure.

The recovery script reprocesses individual monitoring summaries. Temperature-event evaluation is performed separately as part of the complete monitoring pipeline.

### 7. Operational Scenario: Routine Monitoring and Data Quality

At 07:00 UTC on 12 July 2020, the system administrator checks whether all three devices reported measurements during the previous hour and whether the corresponding monitoring windows were processed successfully.

The administrator also investigates whether any unusually long intervals occurred between consecutive sensor measurements.

Before following this example, complete the data ingestion and historical monitoring pipeline steps described above.

#### 7.1. Check Measurement Availability

Retrieve the number of measurements recorded by each device between 06:00 and 07:00 UTC:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT device, COUNT(*) AS measurement_count FROM measurements WHERE ts >= '2020-07-12 06:00:00+00' AND ts < '2020-07-12 07:00:00+00' GROUP BY device ORDER BY device;"
```

**Expected results:**

| Device | Measurement count |
|---|---:|
| 00:0f:00:70:91:0a | 592 |
| 1c:bf:ce:15:ec:4d | 451 |
| b8:27:eb:bf:9d:51 | 976 |
| Total | 2,019 |

All three devices reported measurements during the selected hour. The differences in measurement counts can partly be explained by their different reporting intervals.

If a registered device does not appear in the results, no measurements are stored for that device during the selected period. The administrator should investigate whether this is related to sensor operation, data transmission, or data ingestion.

The presence of measurements from all three devices does not necessarily mean that every expected measurement was received. The intervals between consecutive measurements must also be examined.

#### 7.2. Investigate Measurement Gaps

Check whether any intervals exceeding 30 seconds occurred between consecutive measurements:

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "WITH consecutive_measurements AS (SELECT device, ts, LAG(ts) OVER (PARTITION BY device ORDER BY ts) AS previous_ts FROM measurements WHERE ts < '2020-07-12 07:00:00+00') SELECT device, previous_ts, ts AS current_ts, ROUND(EXTRACT(EPOCH FROM (ts - previous_ts))::numeric, 2) AS gap_seconds FROM consecutive_measurements WHERE ts >= '2020-07-12 06:00:00+00' AND EXTRACT(EPOCH FROM (ts - previous_ts)) > 30 ORDER BY ts;"
```

The query compares consecutive measurement timestamps for each device. Measurements recorded before 06:00 are included when calculating the intervals so that gaps extending across the beginning of the selected period can also be identified.

Only measurements recorded before the simulated current time of 07:00 UTC are considered.

**Expected results:**

| Indicator | Result |
|---|---|
| Number of gaps exceeding 30 seconds | 1 |
| Affected device | 1c:bf:ce:15:ec:4d |
| Previous measurement | 2020-07-12 06:38:25.576254 UTC |
| Next measurement | 2020-07-12 06:38:56.380599 UTC |
| Gap duration | 30.80 seconds |
| Estimated expected reporting interval | 7 seconds |

The administrator identifies a gap of 30.80 seconds for device `1c:bf:ce:15:ec:4d`. This is considerably longer than its estimated reporting interval of seven seconds.

Since measurements were recorded again after the gap, the device did not stop reporting for the remainder of the selected hour.

In an operational system, the administrator could investigate the sensor's communication logs, network connection, and operating status to determine whether a temporary interruption occurred.

These additional sources of information are not available in the historical dataset. The cause of the gap and the exact number of potentially missing measurements therefore cannot be determined.

#### 7.3. Check Monitoring Summary Availability

The administrator checks whether the measurement gap affected the availability of monitoring summaries.

For a one-hour period, 12 five-minute summaries are expected per device. With three registered devices, a total of 36 summaries should be available.

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "SELECT d.device, 12 AS expected_summaries, COUNT(m.window_start) AS available_summaries, 12 - COUNT(m.window_start) AS missing_summaries, ROUND(COUNT(m.window_start) * 100.0 / 12, 2) AS completeness_percentage FROM devices d LEFT JOIN monitoring_summaries m ON d.device = m.device AND m.window_start >= '2020-07-12 06:00:00+00' AND m.window_start < '2020-07-12 07:00:00+00' GROUP BY d.device ORDER BY d.device;"
```

**Expected results:**

| Device | Expected summaries | Available summaries | Missing summaries | Completeness |
|---|---:|---:|---:|---:|
| 00:0f:00:70:91:0a | 12 | 12 | 0 | 100% |
| 1c:bf:ce:15:ec:4d | 12 | 12 | 0 | 100% |
| b8:27:eb:bf:9d:51 | 12 | 12 | 0 | 100% |
| Total | 36 | 36 | 0 | 100% |

All expected monitoring summaries are available, including those for the device with the identified measurement gap.

This demonstrates that an interruption in sensor reporting does not necessarily prevent a monitoring summary from being generated.

However, summary availability alone does not confirm that all windows were successfully processed during a particular monitoring run. Existing summaries may have been generated during an earlier run.

The administrator must therefore also review the processing records associated with the selected monitoring run.

The expected count of 12 summaries per device is specific to the one-hour period used in this example. If a different monitoring period is selected, the expected count must be adjusted accordingly.

#### 7.4. Verify Processing Completeness

Retrieve the monitoring run ID displayed after executing the complete historical monitoring pipeline. Alternatively, use the instructions in the Monitoring Completeness section to retrieve available monitoring runs.

For this operational scenario, select a complete historical monitoring run rather than a run created specifically for failure or recovery testing.

The following query checks whether all expected monitoring windows between 06:00 and 07:00 UTC were successfully processed within the selected run.

Replace `YOUR_RUN_ID` with the actual monitoring run ID before executing the command.

```shell
docker compose exec database psql -U envuser -d environmental_db -P pager=off -c "WITH expected_windows AS (SELECT generate_series('2020-07-12 06:00:00+00'::timestamptz, '2020-07-12 06:55:00+00'::timestamptz, interval '5 minutes') AS window_start), window_status AS (SELECT w.window_start, CASE WHEN COUNT(b.id) FILTER (WHERE b.status = 'success') > 0 THEN 'Successful' WHEN COUNT(b.id) FILTER (WHERE b.status = 'running') > 0 THEN 'Unfinished' WHEN COUNT(b.id) FILTER (WHERE b.status = 'failed') > 0 THEN 'Failed' ELSE 'Missing' END AS status FROM expected_windows w LEFT JOIN processing_batches b ON b.window_start = w.window_start AND b.batch_type = 'monitoring' AND split_part(b.batch_key, '_', 1) = 'YOUR_RUN_ID' GROUP BY w.window_start) SELECT COUNT(*) AS expected_windows, COUNT(*) FILTER (WHERE status = 'Successful') AS successful_windows, COUNT(*) FILTER (WHERE status = 'Failed') AS failed_windows, COUNT(*) FILTER (WHERE status = 'Unfinished') AS unfinished_windows, COUNT(*) FILTER (WHERE status = 'Missing') AS missing_windows, ROUND(COUNT(*) FILTER (WHERE status = 'Successful') * 100.0 / COUNT(*), 2) AS completeness_percentage FROM window_status;"
```

The query generates the 12 expected five-minute windows and compares them with the processing records associated with the selected monitoring run.

A window is classified as successful if at least one successful processing attempt exists, including successful recovery attempts. If no successful attempt exists, the window is classified as unfinished, failed, or missing, depending on the available processing records.

**Expected results for a complete monitoring run:**

| Indicator | Result |
|---|---:|
| Expected windows | 12 |
| Successful windows | 12 |
| Failed windows | 0 |
| Unfinished windows | 0 |
| Missing windows | 0 |
| Processing completeness | 100% |

All 12 expected monitoring windows were successfully processed during the tested monitoring run.

Unlike the summary availability query, which checks individual summaries for each device, this query checks the processing status of each five-minute window within a specific run.

If the processing completeness is below 100%, the administrator should use the incomplete windows report described earlier to identify the affected windows and determine whether recovery is necessary.

The processing records contain the actual timestamps of the processing attempts, whereas `window_start` and `window_end` refer to the historical monitoring period. The query therefore uses the historical window timestamps to evaluate processing completeness retrospectively for the selected hour.

#### 7.5. Interpretation and Administrator Actions

The results of the four checks can be summarized as follows:

| Check | Result | Administrator action |
|---|---|---|
| Measurement availability | All three devices reported measurements. | Continue checking data quality. |
| Measurement gaps | One gap of 30.80 seconds was identified. | Investigate the potential interruption in sensor reporting. |
| Monitoring summary availability | All 36 expected summaries are available. | No missing summaries were identified. |
| Processing completeness | All 12 monitoring windows were successfully processed. | Monitoring window recovery is not required for this period. |

Although an unusually long measurement gap was identified, all expected monitoring summaries are available and all monitoring windows were successfully processed.

The administrator should investigate the potential sensor reporting issue rather than recover an already successful monitoring window. Reprocessing the existing measurements would not restore sensor measurements that were never received.

This example illustrates the difference between sensor data quality, monitoring summary availability, and processing completeness. Each must be evaluated separately to determine whether an issue requires investigation or recovery.

Failed and missing monitoring windows are demonstrated separately in the recovery example and controlled tests described in this README.

All timestamps used in this scenario are expressed in UTC.

## Temperature Threshold Event Logic

Temperature events are detected using the following rules:

- The average temperature must exceed 77°F (equivalent to 25°C).
- At least 10 available temperature readings must be present within a five-minute window.
- Two consecutive elevated windows are required to confirm an event.
- Ongoing elevated conditions are grouped into a single event.
- An active event is closed when a window with sufficient readings returns to a normal temperature.
- Windows with insufficient temperature readings are classified as unknown and do not independently close an active event.

Detected events are stored in the `threshold_events` table.

The temperature threshold and minimum reading count are illustrative monitoring parameters used for this prototype. The dataset documentation identifies the temperature measurements as Fahrenheit.

Instructions for retrieving and interpreting the detected events are provided in the Environmental Officer User Guide.

## Testing and Validation

The system was tested using normal processing, invalid input, simulated database failures, recovery attempts, and repeated execution.

### Functional Tests

| Test | Result |
|---|---|
| Initial data import | Passed |
| Duplicate measurement prevention | Passed |
| Invalid record rejection | Passed |
| Import transaction rollback | Passed |
| Import processing after a simulated failure | Passed |
| Monitoring summary generation | Passed |
| Monitoring transaction rollback | Passed |
| Temperature-event detection and closure | Passed |
| Insufficient temperature reading handling | Passed |
| Duplicate temperature-event prevention | Passed |
| Monitoring completeness reporting | Passed |
| Failed monitoring window recovery | Passed |
| Missing monitoring window recovery | Passed |
| Invalid recovery request rejection | Passed |
| Automatic database initialization | Passed |
| Fresh environment execution | Passed |
| Repeated execution without duplicate data | Passed |
| Temperature threshold boundary verification | Passed |
| Agreement between Python and stored temperature events | Passed |
| Processing failure logging | Passed |
| Recovery under the original monitoring run ID | Passed |
| Completeness reporting after successful recovery | Passed |
| Database integrity after simulated failures and recovery | Passed |
| Environmental officer operational scenario | Passed |
| System administrator operational scenario | Passed |

### Reproducibility Testing

A separate Docker Compose project was created to test whether the system could be initialized and run with an empty database, without having to create tables or register devices manually.

The following results reflect the corrected Fahrenheit threshold:

| Indicator | Initial execution | Repeated execution |
|---|---:|---:|
| CSV records processed | 405,184 | 405,184 |
| Measurements inserted | 405,171 | 0 |
| Duplicate records skipped | 13 | 405,184 |
| Invalid records rejected | 0 | 0 |
| Import batches processed | 406 | 406 |
| Monitoring windows processed | 2,305 | 2,305 |
| New monitoring summaries | 6,915 | 0 |
| Temperature events detected | 0 | 0 |
| Temperature events inserted or updated | 0 | 0 |

The initial monitoring execution achieved 100% processing completeness, with no failed, unfinished, or missing monitoring windows.

No temperature events were detected in the historical dataset because the maximum five-minute average temperature was approximately 30.59°F, which is below the illustrative threshold of 77°F.

Separate scenario tests use simulated temperature values to verify event creation, continuation, and closure.

### Temperature-Event Tests

The configured temperature threshold and minimum reading requirements can be verified using:

```shell
docker compose run --rm importer python scripts/test_temperature_threshold.py
```

The temperature-event detection logic can be tested using:

```shell
docker compose run --rm importer python scripts/test_temperature_scenarios.py
```

The eight scenario tests cover normal temperatures, individual elevated windows, event creation and closure, open events, insufficient readings, non-consecutive elevated windows, unknown conditions during active events, and multiple separate events. All eight scenario tests passed.

Agreement between the Python event detection results and the events stored in PostgreSQL can be verified using:

```shell
docker compose run --rm importer python scripts/test_temperature_events.py
```

The test evaluated all 6,915 historical monitoring summaries. No temperature events were detected, and the Python results matched the stored database results.

Database storage behavior can be tested using:

```shell
docker compose run --rm importer python scripts/test_temperature_storage.py
```

All five storage tests passed, including event insertion, event closure, duplicate prevention, and verification of the final event count.

The storage tests use temporary PostgreSQL tables to avoid modifying the permanent monitoring summaries and threshold events. After testing, the permanent threshold-event table remained unchanged.

### Failure and Recovery Testing

Failure and recovery tests were executed in a separate Docker Compose project to avoid introducing artificial failure records into the main database.

The test environment was initialized using:

```shell
docker compose -p environmental_test up -d database
```

After the database container became healthy, the original dataset was imported and processed:

```shell
docker compose -p environmental_test run --build --rm importer python scripts/import_data.py
```

```shell
docker compose -p environmental_test run --rm importer python scripts/process_monitoring.py
```

The following tests were then executed:

```shell
docker compose -p environmental_test run --rm importer python scripts/test_batch_failure.py
```

```shell
docker compose -p environmental_test run --rm importer python scripts/test_batch_recovery.py
```

```shell
docker compose -p environmental_test run --rm importer python scripts/test_monitoring_failure.py
```

```shell
docker compose -p environmental_test run --rm importer python scripts/test_monitoring_recovery.py
```

The failure tests deliberately introduced database constraint violations. Both unsuccessful operations were recorded in the processing history, including their associated error messages.

The recovery tests demonstrated that measurements and monitoring windows could be reprocessed without creating duplicate records. An additional recovery test verified that a failed monitoring window could be recovered under its original monitoring run ID.

To reproduce this additional test, use the run ID printed by `test_monitoring_failure.py` in the following command:


```shell
docker compose -p environmental_test run --rm importer python scripts/recover_monitoring_window.py YOUR_RUN_ID "2020-07-12T00:00:00+00:00"
```

Replace `YOUR_RUN_ID` with the failed monitoring run ID. The completeness report can then be executed against the same test project and run ID using the instructions in the Monitoring Completeness section, adding `-p environmental_test` after `docker compose` in each command.

| Verification | Result |
|---|---:|
| Artificial measurements remaining after rollback | 0 |
| Summaries containing negative measurement counts | 0 |
| Total stored measurements | 405,171 |
| Total stored monitoring summaries | 6,915 |
| Stored temperature events | 0 |

After completing the tests, the isolated environment was removed using:

```shell
docker compose -p environmental_test down -v
```

**Warning:** The `-v` option removes the database volume associated with the selected Docker Compose project. This command should only be used to remove the isolated test environment.

The main database was checked again after removing the test environment. All original measurements and monitoring summaries remained available.

## Stopping the System

To stop the containers while preserving the stored database contents:

```powershell
docker compose down
```

The PostgreSQL database is stored in a persistent Docker volume.

## Limitations

- The system processes historical sensor data rather than live measurements.
- The five-minute monitoring windows are simulated through sequential processing rather than a real-time scheduler.
- The temperature threshold is illustrative and is not intended to represent an official environmental safety standard.
- Although the dataset documentation identifies temperature measurements as Fahrenheit, the observed temperature range appears unusual for typical environmental conditions. As the actual measurement unit and sensor accuracy could not be independently verified, the documented unit was retained.
- Expected sensor measurement intervals are estimated from the historical dataset.
- Measurement gaps indicate potential missing readings but do not establish the exact number of lost measurements.
- Monitoring window recovery requires manual intervention.
- The system assumes a fixed historical dataset and does not automatically recalculate existing summaries when historical measurements change.
- Monitoring results are accessed through terminal output and SQL queries rather than a graphical dashboard.
- Individual monitoring window recovery does not automatically reevaluate temperature threshold events.
- The system has been tested on Windows, but execution on Linux and macOS has not been independently verified.
- The historical dataset does not contain geographical information, limiting the interpretation of measurements in relation to specific monitoring locations.

## Integration with Live Environmental Sensor Data

The current prototype uses a historical CSV dataset to demonstrate environmental monitoring, data-quality checks, and processing recovery. In an operational municipal monitoring system, measurements would instead be collected from environmental sensors installed at different monitoring locations.

### Data Acquisition

The CSV-based data acquisition process could be replaced with a Python service that periodically retrieves measurements through an API provided by a sensor platform or gateway.

The acquisition service would retrieve newly available measurements, including the device identifier, measurement timestamp, and environmental values. Incoming records would be converted into a format compatible with the existing database structure.

Much of the existing validation logic could be retained, including the validation of timestamps, device identifiers, numerical values, Boolean values, and acceptable measurement ranges.

The existing duplicate prevention mechanism could also be retained. The unique constraint on the combination of device identifier and measurement timestamp would prevent the same measurement from being stored multiple times if an acquisition request were repeated.

Additional error handling would be required to manage communication failures, unavailable sensors, unsuccessful API requests, and interruptions in data transmission.

### Automated Batch Processing

In the current prototype, data ingestion and environmental monitoring are initiated manually. In an operational system, these processes could be executed automatically at predefined intervals using a task scheduler or workflow orchestration service.

Newly received measurements could continue to be imported in batches. The existing batch-processing records could be used to track successful and unsuccessful ingestion attempts, rejected measurements, and duplicate records.

The environmental monitoring process would also require adaptation. Instead of processing the entire historical dataset, it would process newly completed five-minute monitoring windows.

The system would need to account for measurements that arrive late due to communication delays. For example, monitoring windows could be processed after a short waiting period, allowing delayed measurements to arrive before the corresponding summaries are generated.

A mechanism for updating previously generated summaries and reevaluating affected threshold events would also be required when measurements arrive after a window has already been processed.

### Environmental Monitoring and Threshold Events

The existing logic for calculating environmental summaries and detecting temperature threshold events provides a basis for monitoring live measurements.

Environmental summaries could continue to be generated for each device in five-minute windows. The minimum reading count would help distinguish between windows containing sufficient measurements and those for which environmental conditions cannot be reliably assessed.

Before operational deployment, monitoring thresholds and minimum reading requirements would need to be established in consultation with municipal environmental specialists. Measurement units, sensor accuracy, and reporting frequencies would also need to be verified.

Threshold events could be made available to environmental officers through a dashboard or notification service. This would allow officers to identify potentially unusual environmental conditions without manually querying the database.

### Data Quality and Processing Reliability

The existing data-quality and processing-completeness checks could be extended to operate automatically.

For example, the system could periodically check whether registered devices have reported recent measurements and whether the expected monitoring summaries are available.

In addition to identifying gaps between consecutive measurements, the operational system would need to detect devices that have stopped reporting entirely. This would require comparing the timestamp of the most recent measurement with the current time and the expected reporting interval of the device.

Processing records could continue to be used to identify failed, unfinished, or missing monitoring windows. Automatic retry mechanisms could be introduced for temporary processing failures, while administrators could investigate failures that require manual intervention.

The existing monitoring window recovery functionality provides a basis for this process. However, additional functionality would be required to automatically reevaluate threshold events after affected summaries have been recovered or updated.

### Integration with End-User Applications

The PostgreSQL database could serve as the data storage component of a larger environmental monitoring system.

An application programming interface could provide controlled access to environmental summaries, threshold events, device information, and processing records.

Municipal environmental officers could use a dashboard to review recent environmental conditions, compare measurements across monitoring locations, and investigate threshold events.

System administrators could use a separate administrative interface to review sensor reporting activity, data-quality issues, processing failures, and recovery results.

Access controls would be required to ensure that users can only access the information and administrative functionality relevant to their responsibilities.

The current prototype demonstrates the underlying data storage, processing, monitoring, and recovery functionality. Live sensor communication, automated scheduling, end-user interfaces, and operational notifications have not been implemented.

## Future Development

### Additional Sensor Types

The current database structure supports the measurement types available in the historical dataset. Future municipal monitoring requirements may introduce additional environmental parameters, such as carbon dioxide concentrations, noise levels, and fine particulate matter.

The database structure and validation logic would need to be extended to accommodate these measurements. If the number and variety of supported sensor types increase substantially, a more flexible measurement model could be considered. For example, measurement-type definitions could be stored separately from individual measurement values, reducing the need to modify the database structure whenever a new sensor type is introduced.

### Scalability and Distributed Processing

The current prototype uses a single PostgreSQL database and sequential batch processing. This is sufficient for the historical dataset but may become a limitation as the number of registered devices, measurement frequencies, and supported environmental parameters increases.

PostgreSQL table partitioning could be introduced to improve the management of larger measurement tables, particularly when retrieving measurements for specific time periods.

Database replication could support improved availability and distribute read operations across multiple database instances. However, replication alone would not distribute write operations across multiple database nodes.

The Python processing components could also be extended to support parallel processing. Independent monitoring windows or groups of devices could be assigned to separate processing workers, provided that appropriate coordination mechanisms are introduced to prevent conflicting operations and maintain consistent results.

In a larger deployment, the database and processing components could be hosted in a distributed or cloud-based environment. The existing separation between data storage, ingestion, monitoring, and recovery provides a starting point for this transition.

These extensions would require additional performance testing, failure testing, and evaluation of database consistency under concurrent processing conditions.

### Additional Functional Improvements

Further development could also include:

- Real-time sensor data ingestion
- Scheduled monitoring execution
- Automatic retry mechanisms
- Additional environmental threshold rules
- Interactive monitoring dashboards
- Automated notifications for environmental officers
- Registration of additional monitoring devices and locations

These improvements are proposed extensions and have not been implemented in the current prototype.
