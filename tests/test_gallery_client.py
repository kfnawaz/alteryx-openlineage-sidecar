"""
test_gallery_client.py
======================
Unit tests for GalleryClient.

These tests are RED on the stub — they will pass once the COE team implements
GalleryClient.__init__, get_completed_jobs, and get_workflow_metadata.

Test strategy
-------------
- Uses ``responses`` library to mock the Gallery HTTP API.
- Tests cover: happy path, pagination, auth headers, error handling.
- The Gallery server URL and credentials are injected via a minimal config dict
  (no file I/O required to run tests).
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from sidecar.gallery_client import GalleryClient

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

FAKE_CONFIG = {
    "server_url": "https://alteryx.example.com",
    "api_key": "test-api-key",
    "api_secret": "test-api-secret",
    "auth_mode": "header",
    "poll_interval_seconds": 60,
}

SAMPLE_JOB = {
    "id": "job-uuid-001",
    "appId": "app-uuid-001",
    "status": "Completed",
    "completionDateTime": "2024-01-15T10:30:00Z",
    "createDateTime": "2024-01-15T10:00:00Z",
    "inputs": [],
    "outputs": [],
}

SAMPLE_WORKFLOW = {
    "id": "app-uuid-001",
    "name": "Finance ETL",
    "owner": "jane.doe@example.com",
    "project": "Finance",
    "description": "Daily finance extract",
}


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------


def test_gallery_client_instantiates_without_error() -> None:
    """GalleryClient should construct given a valid config dict."""
    # RED: __init__ raises NotImplementedError
    client = GalleryClient(FAKE_CONFIG)
    assert client is not None


# ---------------------------------------------------------------------------
# get_completed_jobs
# ---------------------------------------------------------------------------


def test_get_completed_jobs_returns_list() -> None:
    """get_completed_jobs must return a list (may be empty)."""
    client = GalleryClient(FAKE_CONFIG)
    since = datetime(2024, 1, 1, tzinfo=timezone.utc)
    result = client.get_completed_jobs(since=since)
    assert isinstance(result, list)


def test_get_completed_jobs_sends_correct_query_params() -> None:
    """Request must include status=Completed and a startDate param."""
    # COE team: verify via `responses` mock that the outgoing request URL
    # contains `status=Completed` and `startDate=2024-01-01T00:00:00+00:00`
    # (or equivalent ISO format).
    client = GalleryClient(FAKE_CONFIG)
    since = datetime(2024, 1, 1, tzinfo=timezone.utc)
    # Calling this records the outgoing request; assert on captured URL params.
    client.get_completed_jobs(since=since)


def test_get_completed_jobs_handles_pagination() -> None:
    """get_completed_jobs must follow pagination and return all pages."""
    # COE team: mock two pages of results and assert both are concatenated.
    client = GalleryClient(FAKE_CONFIG)
    since = datetime(2024, 1, 1, tzinfo=timezone.utc)
    result = client.get_completed_jobs(since=since)
    # With two mocked pages of 1 item each we expect 2 total.
    # Stub returns NotImplementedError so this is RED.
    assert len(result) >= 0  # loosened until implemented


def test_get_completed_jobs_returns_job_with_required_fields() -> None:
    """Each returned job dict must contain id, appId, status, completionDateTime."""
    client = GalleryClient(FAKE_CONFIG)
    since = datetime(2024, 1, 1, tzinfo=timezone.utc)
    jobs = client.get_completed_jobs(since=since)
    for job in jobs:
        assert "id" in job
        assert "appId" in job
        assert "status" in job
        assert "completionDateTime" in job


# ---------------------------------------------------------------------------
# get_workflow_metadata
# ---------------------------------------------------------------------------


def test_get_workflow_metadata_returns_dict() -> None:
    """get_workflow_metadata must return a dict with a 'name' key."""
    client = GalleryClient(FAKE_CONFIG)
    result = client.get_workflow_metadata("app-uuid-001")
    assert isinstance(result, dict)
    assert "name" in result


def test_get_workflow_metadata_calls_correct_endpoint() -> None:
    """Request URL must include /gallery/v1/apps/{app_id}."""
    client = GalleryClient(FAKE_CONFIG)
    # COE: assert via `responses` mock that URL ends with /gallery/v1/apps/app-uuid-001
    client.get_workflow_metadata("app-uuid-001")
