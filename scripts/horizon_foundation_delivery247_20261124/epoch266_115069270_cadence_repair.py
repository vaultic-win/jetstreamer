"""Use the qualified fleet reconciler for the already-guarded epoch 266 invocation."""

from hashlib import sha256
from pathlib import Path

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon266-window-115069270-adjacent-fleet-v1/cadence-repair.json"
PREVIOUS = CONTROL / "cycle-epoch266-115069270-v1.py"
PREVIOUS_SHA = "a07901fe48568a0f929cf709431078e5f80b6ef337fcedfd5cb846948c5de027"
CYCLE = CONTROL / "cycle-epoch266-115069270-v2.py"


def checked_fleet(original):
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    repair = bound(sealed(RELEASE))
    assert repair["schema"] == "foundation-epoch266-115069270-cadence-repair-v1"
    assert repair["old_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert repair["cycle"] == sealed(CYCLE) and repair["binding"] == sealed(Path(__file__))
    assert original["fleet"] == repair["previous_fleet"] and original["roster"] == repair["roster"]
    qualification = bound(repair["qualification"])
    assert qualification["schema"] == "foundation-epoch266-115069270-live-cadence-qualification-v1"
    assert qualification["live_window_verified"] and qualification["same_saved_observer"]
    assert qualification["publication_authorized"] is False
    assert repair["fleet"] == qualification["fleet"] == sealed(Path(repair["fleet"]["path"]))
    assert repair["publication_authorized"] is False
    return repair["fleet"]


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    for old, new in (
        ("import epoch266_115069270_cadence as adjacent266_115069270\n",
         "import epoch266_115069270_cadence as adjacent266_115069270\n"
         "import epoch266_115069270_cadence_repair as repair266_115069270\n"),
        ('fleet_image = Path(publication_handoff.checked_image(next266["fleet"]))',
         'fleet_image = Path(publication_handoff.checked_image(repair266_115069270.checked_fleet(next266)))'),
    ):
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    compile(source, str(CYCLE), "exec")
    return source.encode()
