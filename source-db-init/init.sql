-- This script will be run automatically by the source-db container on its first start.

-- Set the Write-Ahead Log (WAL) level to 'logical'
-- This is MANDATORY for Debezium to capture changes.
-- This command is run first to configure the system.
ALTER SYSTEM SET wal_level = 'logical';

-- Create the table for Debezium to monitor
CREATE TABLE test_observation_report (
    id SERIAL PRIMARY KEY,
    lifecycle_state VARCHAR(20),
    report_type VARCHAR(20),
    title VARCHAR(255),
    reporter VARCHAR(100),
    planned_test_id VARCHAR(100),
    planned_test_run_number INTEGER,
    system_id VARCHAR(100),
    affected_platforms TEXT,
    sub_system VARCHAR(100),
    date_time TIMESTAMPTZ DEFAULT NOW(),
    environment VARCHAR(100),
    affected_baseline VARCHAR(100),
    mission_readiness_safety_impact TEXT,
    description TEXT,
    attachments TEXT,
    notes_log TEXT
);


