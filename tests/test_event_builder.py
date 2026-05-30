"""
test_event_builder.py
=====================
Unit tests for event_builder.build_run_event().

These tests are RED on the stub.  The COE team's implementation must make
all of them GREEN.

Covers
------
- eventType mapping (Completed → COMPLETE, any other → FAIL)
- eventTime format (ISO 8601 UTC)
- run.runId equals Gallery job id
- job.namespace uses server_url hostname
- job.name equals workflow name
- inputs / outputs namespace resolution via connection_mappings
- fallback namespace for unmatched connections
- empty inputs/outputs list is valid
"""

from __future__ import annotations

import pytest

from sidecar.event_builder import build_run_event

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

BASE_CONFIG = {
    "alteryx": {
        "server_url": "https://alteryx.example.com",
    },
    "connection_mappings": [
        {
            "connection_name_pattern": "ODBC - SQL Server - PROD*",
            "namespace_template": "mssql://prod-sql-01.example.com/{database}",
        },
        {
            "connection_name_pattern": "*",
            "namespace_template": "unknown://{connection_name}",
        },
    ],
}

COMPLETED_JOB: dict = {
    "id": "job-uuid-001",
    "appId": "app-uuid-001",
    "status": "Completed",
    "completionDateTime": "2024-01-15T10:30:00Z",
    "createDateTime": "2024-01-15T10:00:00Z",
    "inputs": [],
    "outputs": [],
}

FAILED_JOB: dict = {**COMPLETED_JOB, "status": "Error"}

WORKFLOW: dict = {
    "id": "app-uuid-001",
    "name": "Finance ETL",
    "owner": "jane.doe@example.com",
    "project": "Finance",
}


# ---------------------------------------------------------------------------
# eventType
# ---------------------------------------------------------------------------


def test_event_type_complete_for_successful_job() -> None:
    event = build_run_event(COMPLETED_JOB, WORKFLOW, BASE_CONFIG)
    assert event["eventType"] == "COMPLETE"


def test_event_type_fail_for_errored_job() -> None:
    event = build_run_event(FAILED_JOB, WORKFLOW, BASE_CONFIG)
    assert event["eventType"] == "FAIL"


# ---------------------------------------------------------------------------
# eventTime
# ---------------------------------------------------------------------------


def test_event_time_is_iso8601_utc() -> None:
    """eventTime must be parseable as a UTC ISO 8601 timestamp."""
    from datetime import datetime, timezone

    event = build_run_event(COMPLETED_JOB, WORKFLOW, BASE_CONFIG)
    ts = event["eventTime"]
    # Must be a string
    assert isinstance(ts, str)
    # Must parse without error
    parsed = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    assert parsed.tzinfo is not None


def test_event_time_matches_completion_datetime() -> None:
    from datetime import datetime, timezone

    event = build_run_event(COMPLETED_JOB, WORKFLOW, BASE_CONFIG)
    parsed = datetime.fromisoformat(event["eventTime"].replace("Z", "+00:00"))
    expected = datetime(2024, 1, 15, 10, 30, 0, tzinfo=timezone.utc)
    assert parsed == expected


# ---------------------------------------------------------------------------
# run
# ---------------------------------------------------------------------------


def test_run_id_equals_job_id() -> None:
    event = build_run_event(COMPLETED_JOB, WORKFLOW, BASE_CONFIG)
    assert event["run"]["runId"] == "job-uuid-001"


def test_run_has_facets_key() -> None:
    event = build_run_event(COMPLETED_JOB, WORKFLOW, BASE_CONFIG)
    assert "facets" in event["run"]


# ---------------------------------------------------------------------------
# job
# ---------------------------------------------------------------------------


def test_job_namespace_uses_server_hostname() -> None:
    event = build_run_event(COMPLETED_JOB, WORKFLOW, BASE_CONFIG)
    assert event["job"]["namespace"] == "alteryx://alteryx.example.com"


def test_job_name_equals_workflow_name() -> None:
    event = build_run_event(COMPLETED_JOB, WORKFLOW, BASE_CONFIG)
    assert event["job"]["name"] == "Finance ETL"


def test_job_has_facets_key() -> None:
    event = build_run_event(COMPLETED_JOB, WORKFLOW, BASE_CONFIG)
    assert "facets" in event["job"]


# ---------------------------------------------------------------------------
# inputs / outputs
# ---------------------------------------------------------------------------


def test_empty_inputs_outputs_valid() -> None:
    event = build_run_event(COMPLETED_JOB, WORKFLOW, BASE_CONFIG)
    assert isinstance(event["inputs"], list)
    assert isinstance(event["outputs"], list)


def test_input_namespace_resolved_via_mapping() -> None:
    job_with_input = {
        **COMPLETED_JOB,
        "inputs": [
            {
                "connection_name": "ODBC - SQL Server - PROD - Finance",
                "database": "FinanceDB",
                "schema": "dbo",
                "table": "accounts",
            }
        ],
    }
    event = build_run_event(job_with_input, WORKFLOW, BASE_CONFIG)
    assert len(event["inputs"]) == 1
    ns = event["inputs"][0]["namespace"]
    assert ns.startswith("mssql://prod-sql-01.example.com/")


def test_input_name_is_schema_dot_table_when_available() -> None:
    job_with_input = {
        **COMPLETED_JOB,
        "inputs": [
            {
                "connection_name": "ODBC - SQL Server - PROD - Finance",
                "database": "FinanceDB",
                "schema": "dbo",
                "table": "accounts",
            }
        ],
    }
    event = build_run_event(job_with_input, WORKFLOW, BASE_CONFIG)
    assert event["inputs"][0]["name"] == "dbo.accounts"


def test_unmatched_connection_uses_unknown_namespace() -> None:
    job_with_input = {
        **COMPLETED_JOB,
        "inputs": [
            {
                "connection_name": "Some Exotic Connection",
            }
        ],
    }
    event = build_run_event(job_with_input, WORKFLOW, BASE_CONFIG)
    ns = event["inputs"][0]["namespace"]
    assert ns.startswith("unknown://")


# ---------------------------------------------------------------------------
# Top-level required fields
# ---------------------------------------------------------------------------


def test_event_contains_producer_field() -> None:
    event = build_run_event(COMPLETED_JOB, WORKFLOW, BASE_CONFIG)
    assert "producer" in event
    assert isinstance(event["producer"], str)


def test_event_contains_schema_url() -> None:
    event = build_run_event(COMPLETED_JOB, WORKFLOW, BASE_CONFIG)
    assert "schemaURL" in event
    assert "openlineage.io" in event["schemaURL"]
