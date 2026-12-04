"""Bind the epoch 296 launcher to the qualified 128157157 fleet release."""
from pathlib import Path

from ordinary249.delivery248 import bound
from epoch258_retry_cadence import sealed
import epoch296_128157157_cadence as cadence

RELEASE = Path("/var/lib/jetstreamer/horizon296-128157157-launch-v2/acceptance.json")


def checked_release():
    baseline = cadence.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch296-128157157-launch-release-v2"
    assert release["baseline"] == sealed(cadence.RELEASE)
    assert release["binding"] == sealed(Path(__file__))
    launcher = sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["launcher296"] == launcher
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return baseline | {"launcher296": launcher}
