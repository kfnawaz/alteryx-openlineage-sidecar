"""
event_builder.py — Alteryx Job → OpenLineage RunEvent
======================================================
Converts a raw Alteryx Gallery job dict (plus its workflow metadata) into a
valid OpenLineage ``RunEvent`` dict that can be POSTed to the receiver.

OpenLineage RunEvent contract (v2.0.2)
---------------------------------------
The emitted dict must conform to the official schema at:
https://openlineage.io/spec/2-0-2/OpenLineage.json

Minimum required shape::

    {
      "eventType": "COMPLETE" | "FAIL",
      "eventTime": "<ISO-8601 UTC>",
      "run": {
        "runId": "<UUID>",
        "facets": {}
      },
      "job": {
        "namespace": "alteryx://<server_hostname>",
        "name": "<workflow name>",
        "facets": {}
      },
      "inputs":  [{"namespace": "...", "name": "...", "facets": {}}],
      "outputs": [{"namespace": "...", "name": "...", "facets": {}}],
      "producer": "https://github.com/your-org/alteryx-openlineage-sidecar",
      "schemaURL": "https://openlineage.io/spec/2-0-2/OpenLineage.json#/definitions/RunEvent"
    }

Connection namespace resolution
---------------------------------
``inputs`` and ``outputs`` namespaces are resolved from the
``connection_mappings`` config list using fnmatch-style glob patterns.
Patterns are evaluated in order; the first match wins.

Example config::

    connection_mappings:
      - connection_name_pattern: "ODBC - SQL Server - PROD*"
        namespace_template: "mssql://prod-sql-01.example.com/{database}"
      - connection_name_pattern: "*"
        namespace_template: "unknown://{connection_name}"

Template variables available for substitution: ``{database}``,
``{schema}``, ``{table}``, ``{connection_name}``.  Variables not present in
the job metadata are substituted with the literal string ``"unknown"``.

COE team implementation notes
------------------------------
- ``job["status"]`` == ``"Completed"`` → ``eventType = "COMPLETE"``
- Any other status → ``eventType = "FAIL"``
- ``run.runId`` must be the Gallery job ``id`` field cast to a string.
  If it is already a UUID string, use it as-is; otherwise wrap in a
  deterministic UUID5 so the schema validator accepts it.
- ``eventTime`` must be the job's ``completionDateTime`` in ISO 8601 UTC
  (append ``Z`` or use ``+00:00`` offset).
- ``inputs`` / ``outputs`` lists may be empty if the job carries no
  connection metadata — that is valid per the OpenLineage schema.
- Do NOT hardcode any namespace strings; all resolution goes through
  ``connection_mappings``.
"""

from __future__ import annotations

from typing import Any


def build_run_event(
    job: dict[str, Any],
    workflow: dict[str, Any],
    config: dict[str, Any],
) -> dict[str, Any]:
    """Build an OpenLineage RunEvent dict from a Gallery job.

    Parameters
    ----------
    job:
        Raw job dict returned by ``GalleryClient.get_completed_jobs()``.
        Must contain ``id``, ``status``, ``completionDateTime``, and
        optionally ``inputs`` / ``outputs`` connection lists.
    workflow:
        Workflow metadata dict returned by
        ``GalleryClient.get_workflow_metadata(job["appId"])``.
        Must contain ``name`` at minimum.
    config:
        Full loaded config dict (top-level).  The builder reads
        ``config["alteryx"]["server_url"]`` for the job namespace and
        ``config["connection_mappings"]`` for namespace resolution.

    Returns
    -------
    dict
        A dict that validates against the OpenLineage RunEvent v2.0.2 JSON
        schema.  See ``tests/test_contract.py`` for the acceptance test.

    Raises
    ------
    KeyError
        If required fields are absent from *job* or *workflow*.
    ValueError
        If ``completionDateTime`` cannot be parsed as ISO 8601.
    """
    raise NotImplementedError(
        "build_run_event is a stub — COE team must implement."
    )


# ---------------------------------------------------------------------------
# Internal helpers — COE team: implement these or inline the logic above
# ---------------------------------------------------------------------------

def _resolve_namespace(
    connection_name: str,
    connection_meta: dict[str, Any],
    mappings: list[dict[str, Any]],
) -> str:
    """Resolve a connection name to an OpenLineage namespace string.

    Iterates *mappings* in order and returns the namespace produced by the
    first pattern that matches *connection_name* (fnmatch glob semantics).

    Parameters
    ----------
    connection_name:
        The display name of the Alteryx connection (e.g. ``"ODBC - SQL Server - PROD - Finance"``).
    connection_meta:
        Metadata dict for the connection as returned by the Gallery API.
        May contain ``database``, ``schema``, ``table``, and other keys used
        in namespace template substitution.
    mappings:
        The ``connection_mappings`` list from config.

    Returns
    -------
    str
        Resolved namespace URI.
    """
    raise NotImplementedError(
        "_resolve_namespace is a stub — COE team must implement."
    )


def _resolve_dataset_name(connection_meta: dict[str, Any]) -> str:
    """Derive the OpenLineage dataset name from connection metadata.

    Returns ``"{schema}.{table}"`` when both are available, otherwise falls
    back to ``"{connection_name}"``.

    Parameters
    ----------
    connection_meta:
        Connection metadata dict from the Gallery job payload.

    Returns
    -------
    str
        Dataset name string.
    """
    raise NotImplementedError(
        "_resolve_dataset_name is a stub — COE team must implement."
    )
