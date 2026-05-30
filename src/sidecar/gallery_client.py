"""
gallery_client.py — Alteryx Gallery API v1 Client
==================================================
Wraps the Alteryx Server Gallery API v1 to retrieve completed job records
and workflow (app) metadata.

Authentication
--------------
The Gallery API supports two auth patterns — configure via ``config.alteryx.auth_mode``:

``header`` (default):
    Adds ``x-api-key: <api_key>`` to every request. Some self-hosted Gallery
    deployments accept this simple pattern.

``oauth1`` (recommended for Server 2022+):
    Uses OAuth 1.0a with ``apiKey`` + ``apiSecret`` to sign each request.
    Requires the ``requests-oauthlib`` package (add to pyproject.toml if used).
    COE team: implement this branch if the Gallery server returns 401 on ``header`` mode.

Example config block::

    alteryx:
      server_url: https://<alteryx-server-hostname>
      api_key: <from-k8s-secret>
      api_secret: <from-k8s-secret>
      auth_mode: header        # or "oauth1"
      poll_interval_seconds: 300

COE team implementation notes
------------------------------
- Base URL for all calls: ``{server_url}/gallery/v1``
- All responses are JSON; raise on non-2xx unless noted.
- The Gallery API paginates with ``?page=&pageSize=`` query params.
  Implement pagination in ``get_completed_jobs`` — do not assume a single page
  covers all results for the polling window.
- ``get_workflow_metadata`` responses may be cached in memory (LRU, TTL ~1 h)
  to avoid hammering the API on every poll cycle.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import structlog

log = structlog.get_logger(__name__)


class GalleryClient:
    """Client for the Alteryx Gallery REST API v1.

    Parameters
    ----------
    config:
        The ``alteryx`` sub-dict from the loaded YAML config (see
        ``config/config.yaml.template``).  Expected keys: ``server_url``,
        ``api_key``, ``api_secret``, ``auth_mode``.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        self._config = config
        # TODO (COE): initialise requests.Session with auth headers/OAuth here.
        raise NotImplementedError(
            "GalleryClient.__init__ is a stub — COE team must implement."
        )

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def get_completed_jobs(self, since: datetime) -> list[dict[str, Any]]:
        """Return all Gallery jobs that completed after *since*.

        Calls ``GET /gallery/v1/jobs/all`` with ``status=Completed`` and
        ``startDate={since.isoformat()}``.  Handles pagination automatically.

        Parameters
        ----------
        since:
            UTC datetime lower-bound (exclusive).  Jobs whose
            ``completionDateTime`` is <= this value are skipped.

        Returns
        -------
        list[dict]
            Raw Gallery API job objects.  Each dict contains at minimum:

            .. code-block:: json

                {
                  "id": "<gallery-job-id>",
                  "appId": "<workflow-app-id>",
                  "status": "Completed",
                  "completionDateTime": "2024-01-15T10:30:00Z",
                  "createDateTime": "2024-01-15T10:00:00Z",
                  "inputs": [...],
                  "outputs": [...]
                }

            Consult Alteryx Gallery API docs for the full schema.

        Raises
        ------
        requests.HTTPError
            On non-2xx responses that are not recoverable.
        """
        raise NotImplementedError(
            "get_completed_jobs is a stub — COE team must implement."
        )

    def get_workflow_metadata(self, app_id: str) -> dict[str, Any]:
        """Return metadata for a single Alteryx workflow (app).

        Calls ``GET /gallery/v1/apps/{app_id}``.

        Parameters
        ----------
        app_id:
            The Gallery ``appId`` string (UUID format).

        Returns
        -------
        dict
            Workflow metadata.  The event builder expects at minimum:

            .. code-block:: json

                {
                  "id": "<app-id>",
                  "name": "My Workflow Name",
                  "owner": "jane.doe@example.com",
                  "project": "Finance",
                  "description": "Optional description"
                }

        Raises
        ------
        requests.HTTPError
            On non-2xx responses.
        """
        raise NotImplementedError(
            "get_workflow_metadata is a stub — COE team must implement."
        )
