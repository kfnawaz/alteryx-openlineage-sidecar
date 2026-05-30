"""
test_contract.py — OpenLineage Schema Acceptance Test
======================================================
THIS IS THE GATE.

The COE team must pass every test in this file before handing the
implementation back to the DataCompass team.

What it does
------------
Calls ``build_run_event()`` with representative inputs and validates the
output against the official OpenLineage RunEvent JSON schema (v2.0.2).

Schema source
-------------
The schema is fetched from the official OpenLineage spec URL at test time::

    https://openlineage.io/spec/2-0-2/OpenLineage.json

A local bundled copy is used as a fallback (``tests/openlineage_schema.json``)
so CI can run offline.  COE team: download and commit the schema file::

    curl -o tests/openlineage_schema.json \\
        https://openlineage.io/spec/2-0-2/OpenLineage.json

Validation target
-----------------
The emitted dict is validated against the ``RunEvent`` definition within the
schema, i.e.::

    schema["definitions"]["RunEvent"]

Failure
-------
If ``build_run_event()`` raises ``NotImplementedError`` (stub) or returns a
dict that does not conform to the schema, every test in this file fails.
That is by design — this file is the acceptance gate.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import jsonschema
import pytest

from sidecar.event_builder import build_run_event

# ---------------------------------------------------------------------------
# Schema loading
# ---------------------------------------------------------------------------

_SCHEMA_URL = "https://openlineage.io/spec/2-0-2/OpenLineage.json"
_SCHEMA_LOCAL = Path(__file__).parent / "openlineage_schema.json"


def _load_schema() -> dict[str, Any]:
    """Load the OpenLineage RunEvent JSON schema.

    Prefers the local bundled copy; falls back to fetching from the internet.
    """
    if _SCHEMA_LOCAL.exists():
        with _SCHEMA_LOCAL.open() as f:
            return json.load(f)  # type: ignore[no-any-return]

    # Online fallback
    import urllib.request

    with urllib.request.urlopen(_SCHEMA_URL, timeout=10) as resp:  # noqa: S310
        return json.loads(resp.read())  # type: ignore[no-any-return]


_FULL_SCHEMA: dict[str, Any] = {}


def _get_run_event_validator() -> jsonschema.Draft7Validator:
    """Return a validator scoped to the RunEvent definition."""
    global _FULL_SCHEMA
    if not _FULL_SCHEMA:
        _FULL_SCHEMA = _load_schema()

    run_event_schema = {
        **_FULL_SCHEMA,
        "$ref": "#/definitions/RunEvent",
    }
    resolver = jsonschema.RefResolver.from_schema(_FULL_SCHEMA)
    return jsonschema.Draft7Validator(run_event_schema, resolver=resolver)


# ---------------------------------------------------------------------------
# Shared test fixtures
# ---------------------------------------------------------------------------

CONFIG = {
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

COMPLETED_JOB: dict[str, Any] = {
    "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "appId": "f1e2d3c4-b5a6-7890-fedc-ba0987654321",
    "status": "Completed",
    "completionDateTime": "2024-01-15T10:30:00Z",
    "createDateTime": "2024-01-15T10:00:00Z",
    "inputs": [
        {
            "connection_name": "ODBC - SQL Server - PROD - Finance",
            "database": "FinanceDB",
            "schema": "dbo",
            "table": "gl_transactions",
        }
    ],
    "outputs": [
        {
            "connection_name": "ODBC - SQL Server - PROD - Finance",
            "database": "FinanceDB",
            "schema": "reporting",
            "table": "gl_summary",
        }
    ],
}

FAILED_JOB: dict[str, Any] = {
    **COMPLETED_JOB,
    "id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
    "status": "Error",
}

WORKFLOW: dict[str, Any] = {
    "id": "f1e2d3c4-b5a6-7890-fedc-ba0987654321",
    "name": "Finance GL Extract",
    "owner": "jane.doe@example.com",
    "project": "Finance",
    "description": "Extracts general ledger transactions nightly",
}


# ---------------------------------------------------------------------------
# Contract tests
# ---------------------------------------------------------------------------


class TestRunEventContract:
    """All tests in this class are ACCEPTANCE CRITERIA for the COE team."""

    def test_completed_job_validates_against_schema(self) -> None:
        """A COMPLETE RunEvent must validate against OpenLineage RunEvent schema."""
        validator = _get_run_event_validator()
        event = build_run_event(COMPLETED_JOB, WORKFLOW, CONFIG)
        errors = list(validator.iter_errors(event))
        assert errors == [], (
            "Schema validation failed:\n"
            + "\n".join(f"  - {e.json_path}: {e.message}" for e in errors)
        )

    def test_failed_job_validates_against_schema(self) -> None:
        """A FAIL RunEvent must also validate against the schema."""
        validator = _get_run_event_validator()
        event = build_run_event(FAILED_JOB, WORKFLOW, CONFIG)
        errors = list(validator.iter_errors(event))
        assert errors == [], (
            "Schema validation failed:\n"
            + "\n".join(f"  - {e.json_path}: {e.message}" for e in errors)
        )

    def test_event_type_is_complete_string(self) -> None:
        event = build_run_event(COMPLETED_JOB, WORKFLOW, CONFIG)
        assert event["eventType"] == "COMPLETE"

    def test_event_type_is_fail_string(self) -> None:
        event = build_run_event(FAILED_JOB, WORKFLOW, CONFIG)
        assert event["eventType"] == "FAIL"

    def test_run_id_is_non_empty_string(self) -> None:
        event = build_run_event(COMPLETED_JOB, WORKFLOW, CONFIG)
        assert isinstance(event["run"]["runId"], str)
        assert len(event["run"]["runId"]) > 0

    def test_job_namespace_format(self) -> None:
        event = build_run_event(COMPLETED_JOB, WORKFLOW, CONFIG)
        assert event["job"]["namespace"].startswith("alteryx://")

    def test_inputs_are_list_of_dicts(self) -> None:
        event = build_run_event(COMPLETED_JOB, WORKFLOW, CONFIG)
        assert isinstance(event["inputs"], list)
        for item in event["inputs"]:
            assert "namespace" in item
            assert "name" in item

    def test_outputs_are_list_of_dicts(self) -> None:
        event = build_run_event(COMPLETED_JOB, WORKFLOW, CONFIG)
        assert isinstance(event["outputs"], list)
        for item in event["outputs"]:
            assert "namespace" in item
            assert "name" in item

    def test_producer_is_uri(self) -> None:
        event = build_run_event(COMPLETED_JOB, WORKFLOW, CONFIG)
        assert event["producer"].startswith("http")

    def test_schema_url_points_to_openlineage(self) -> None:
        event = build_run_event(COMPLETED_JOB, WORKFLOW, CONFIG)
        assert "openlineage.io" in event["schemaURL"]

    def test_empty_inputs_outputs_still_valid(self) -> None:
        """Jobs with no connection metadata must still produce a valid event."""
        validator = _get_run_event_validator()
        minimal_job = {
            **COMPLETED_JOB,
            "inputs": [],
            "outputs": [],
        }
        event = build_run_event(minimal_job, WORKFLOW, CONFIG)
        errors = list(validator.iter_errors(event))
        assert errors == [], (
            "Schema validation failed for minimal job:\n"
            + "\n".join(f"  - {e.json_path}: {e.message}" for e in errors)
        )
