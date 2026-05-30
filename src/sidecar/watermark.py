"""
watermark.py — Persistent Poll Watermark
=========================================
Persists the timestamp of the last successfully processed Gallery job to a
JSON file on a Kubernetes PersistentVolumeClaim.  This ensures the polling
loop resumes from the correct point after a pod restart.

File format
-----------
The watermark file is a single JSON object::

    {"last_processed": "2024-01-15T10:30:00+00:00"}

The ``last_processed`` value is an ISO 8601 string with UTC offset.

Default watermark
-----------------
If the watermark file does not exist (first run or PVC was recycled) the
``get()`` method returns ``datetime.now(UTC) - timedelta(hours=24)``.
This provides a 24-hour back-fill window on first boot, which the COE team
can tune via config if needed.

PVC mount
---------
The file path should point inside the PVC mount (``/data/watermark.json``
by default — see ``config/config.yaml.template``).  The Deployment manifest
mounts the PVC at ``/data``.

COE team implementation notes
------------------------------
- Use ``fcntl.flock`` (or equivalent) if concurrent access is ever possible,
  though a single-replica Deployment makes that unlikely.
- ``set()`` should write atomically: write to a temp file and ``os.replace()``
  to avoid a corrupt watermark on pod eviction mid-write.
- Both ``get()`` and ``set()`` should log at DEBUG level.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import structlog

log = structlog.get_logger(__name__)


class WatermarkStore:
    """Read/write the last-processed timestamp to a local JSON file.

    Parameters
    ----------
    file_path:
        Absolute path to the watermark JSON file.  Parent directory must
        exist (it will be the PVC mount point in Kubernetes).
    """

    def __init__(self, file_path: str) -> None:
        self._file_path = file_path
        # TODO (COE): store file_path; no other initialisation required.
        raise NotImplementedError(
            "WatermarkStore.__init__ is a stub — COE team must implement."
        )

    def get(self) -> datetime:
        """Return the last-processed timestamp.

        Returns
        -------
        datetime
            A timezone-aware UTC datetime.  Returns
            ``datetime.now(UTC) - timedelta(hours=24)`` if the watermark file
            does not exist or cannot be parsed.
        """
        raise NotImplementedError(
            "WatermarkStore.get is a stub — COE team must implement."
        )

    def set(self, ts: datetime) -> None:
        """Persist *ts* as the new last-processed timestamp.

        Parameters
        ----------
        ts:
            UTC datetime of the most recently successfully emitted job.
            Must be timezone-aware.

        Raises
        ------
        OSError
            If the file cannot be written (e.g. PVC not mounted, permissions).
        """
        raise NotImplementedError(
            "WatermarkStore.set is a stub — COE team must implement."
        )
