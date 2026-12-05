"""Adopt the epoch 230 live forecast before Foundation's scheduled observation."""

import hashlib
import json
import os
from pathlib import Path
import runpy
import sys

CONTROL = Path("/var/lib/jetstreamer/horizon-seven-publication-controller-v222")
RELEASE = Path("/var/lib/jetstreamer/horizon230-retained-99579782-retry-fleet-v1/acceptance.json")
BINDING = CONTROL / "epoch230_99579782_retry_cadence.py"
STATUS = CONTROL / "epoch230_99579782_retry_status.py"
INSTALL = Path("/var/lib/jetstreamer/horizon230-retained-99579782-retry-runtime-v1/status-overlay-release.json")


def reference(path):
    path = Path(path)
    assert path.resolve() == path and path.stat().st_uid == 0 and not path.stat().st_mode & 0o222
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def checked_status_release():
    reference(INSTALL)
    installation = json.loads(INSTALL.read_bytes())
    assert installation["schema"] == "foundation-epoch230-99579782-retry-status-overlay-v1"
    assert installation["previous_release"] == reference(RELEASE)
    assert installation["previous_binding"] == reference(BINDING)
    assert installation["entrypoint"] == reference(__file__)
    assert installation["status_module"] == reference(STATUS)
    assert installation["archive_publication_authorized"] is False
    return installation


def install():
    checked_status_release()
    import epoch230_99579782_retry_status
    import focused_foundation_status

    epoch230_99579782_retry_status.install(focused_foundation_status)


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0 and sys.argv[1:] == ["run"]
    install()
    sys.argv[0] = str(BINDING)
    runpy.run_path(str(BINDING), run_name="__main__")
