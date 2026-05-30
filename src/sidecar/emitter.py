"""
emitter.py — OpenLineage Event Emitter
=======================================
POSTs OpenLineage RunEvent dicts to the DataCompass receiver endpoint.

Retry behaviour
---------------
On HTTP 5xx responses the emitter retries up to ``config.receiver.retry_attempts``
times using exponential back-off:

    delay = 2 ** attempt   (seconds)

Attempts: 1 → 2 s, 2 → 4 s, 3 → 8 s, …

On 4xx responses (client error) the emitter does NOT retry — the event is
malformed and retrying will not help.  Log the response body for diagnosis.

This function NEVER raises.  All exceptions are caught, logged via structlog,
and represented as a ``False`` return value so the polling loop can continue.

Auth header
-----------
Every request includes::

    Authorization: ApiKey {receiver.api_key}
    Content-Type: application/json

Example config block::

    receiver:
      url: https://openlineage-receiver.datacompass.svc.cluster.local/api/v1/lineage
      api_key: <from-k8s-secret>
      timeout_seconds: 30
      retry_attempts: 3

COE team implementation notes
------------------------------
- Use ``requests.Session`` for connection pooling across poll cycles.
- Log the HTTP status code and (truncated) response body on every non-2xx.
- On successful emit log ``job_id`` and ``event_type`` at INFO level.
- The receiver URL is cluster-internal; connection errors likely mean a
  network policy or DNS issue, not an application bug.
"""

from __future__ import annotations

from typing import Any

import structlog

log = structlog.get_logger(__name__)


def emit(event: dict[str, Any], config: dict[str, Any]) -> bool:
    """POST an OpenLineage RunEvent to the configured receiver endpoint.

    Parameters
    ----------
    event:
        A valid OpenLineage RunEvent dict as produced by
        ``event_builder.build_run_event()``.
    config:
        Full loaded config dict.  Reads ``config["receiver"]`` for URL,
        API key, timeout, and retry settings.

    Returns
    -------
    bool
        ``True`` if the receiver responded with HTTP 2xx.
        ``False`` for any error (connection failure, timeout, 4xx, 5xx after
        exhausting retries).  Never raises.
    """
    raise NotImplementedError(
        "emit is a stub — COE team must implement."
    )
