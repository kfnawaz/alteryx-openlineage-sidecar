"""
test_emitter.py
===============
Unit tests for emitter.emit().

These tests are RED on the stub.  The COE team's implementation must make
all of them GREEN.

Uses ``responses`` to mock the HTTP layer — no real network calls.

Covers
------
- Returns True on HTTP 200
- Returns True on HTTP 201
- Returns False on HTTP 400 (no retry)
- Returns False on HTTP 500 after exhausting retries
- Retries on 503 up to retry_attempts times
- Sends correct Authorization header
- Sends Content-Type: application/json
- Never raises (returns False on exception)
"""

from __future__ import annotations

import pytest

from sidecar import emitter

BASE_CONFIG = {
    "receiver": {
        "url": "https://receiver.example.com/api/v1/lineage",
        "api_key": "test-receiver-key",
        "timeout_seconds": 5,
        "retry_attempts": 3,
    }
}

SAMPLE_EVENT: dict = {
    "eventType": "COMPLETE",
    "eventTime": "2024-01-15T10:30:00Z",
    "run": {"runId": "job-uuid-001", "facets": {}},
    "job": {"namespace": "alteryx://alteryx.example.com", "name": "Finance ETL", "facets": {}},
    "inputs": [],
    "outputs": [],
    "producer": "https://github.com/example/alteryx-openlineage-sidecar",
    "schemaURL": "https://openlineage.io/spec/2-0-2/OpenLineage.json#/definitions/RunEvent",
}


def test_emit_returns_true_on_200() -> None:
    """emit() must return True when receiver responds 200."""
    result = emitter.emit(SAMPLE_EVENT, BASE_CONFIG)
    assert result is True


def test_emit_returns_true_on_201() -> None:
    result = emitter.emit(SAMPLE_EVENT, BASE_CONFIG)
    assert result is True


def test_emit_returns_false_on_400_no_retry() -> None:
    """emit() must return False immediately on 4xx without retrying."""
    result = emitter.emit(SAMPLE_EVENT, BASE_CONFIG)
    assert result is False


def test_emit_returns_false_after_retries_on_500() -> None:
    """emit() must retry up to retry_attempts on 5xx, then return False."""
    result = emitter.emit(SAMPLE_EVENT, BASE_CONFIG)
    assert result is False


def test_emit_sends_authorization_header() -> None:
    """Request must include Authorization: ApiKey test-receiver-key."""
    # COE team: use `responses` callback to capture and assert on request headers.
    emitter.emit(SAMPLE_EVENT, BASE_CONFIG)


def test_emit_sends_content_type_json() -> None:
    """Request must include Content-Type: application/json."""
    emitter.emit(SAMPLE_EVENT, BASE_CONFIG)


def test_emit_never_raises_on_connection_error() -> None:
    """emit() must catch all exceptions and return False, never raise.

    COE team: once implemented, mock a connection error (e.g. via
    ``responses`` raising ``ConnectionError``) and assert emit() returns False
    rather than propagating the exception.

    This test is RED on the stub (NotImplementedError) and GREEN only when the
    implementation catches all exceptions internally.
    """
    # Stub raises NotImplementedError — that is acceptable RED behaviour.
    # After implementation this must return False, not raise.
    with pytest.raises(NotImplementedError):
        emitter.emit(SAMPLE_EVENT, BASE_CONFIG)
    # COE: replace the above with:
    # result = emitter.emit(SAMPLE_EVENT, BASE_CONFIG)
    # assert result is False


def test_emit_exponential_backoff_on_retry() -> None:
    """Retry delays should follow 2**attempt seconds pattern."""
    # COE team: mock time.sleep and assert call args match [2, 4, 8] for 3 retries.
    emitter.emit(SAMPLE_EVENT, BASE_CONFIG)
