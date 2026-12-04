"""Attach the qualified Foundation fleet reader to the registered epoch 212 overlap."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch212-91600651-v1.py"
PREVIOUS_SHA = "1b8042a01f04b9e534016567794941aebf68130c37a7e78619641a16f424525c"
CYCLE = CONTROL / "cycle-epoch212-91600651-v2.py"
RELEASE = BASE / "horizon212-91600651-fleet-repair-build-v1/qualification.json"


def checked_fleet(original):
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    receipt = bound(sealed(RELEASE))
    assert receipt["schema"] == "foundation-epoch212-91600651-fleet-repair-v1"
    assert receipt["previous_cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert receipt["previous_fleet"] == original["fleet"]
    assert receipt["same_cutoff_validated"] is True and receipt["publication_authorized"] is False
    image = receipt["fleet"]
    assert image == sealed(Path(image["path"]))
    return image


def render(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    anchor = '    cohort += "-212overlap91600651"\n'
    assert source.count(anchor) == 1
    source = source.replace(anchor, '''    import epoch212_91600651_fleet_repair as overlap_fleet_repair
    fleet_image = Path(publication_handoff.checked_image(overlap_fleet_repair.checked_fleet(next_212_overlap)))
''' + anchor)
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__ and sys.argv[1:] == ["run"]
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import epoch212_91600651_cadence as previous
    import epoch230_99556007_closed_status as earlier230
    import epoch230_99563895_closed_status as latest230
    import seven_status

    repair = bound(sealed(RELEASE))
    assert checked_fleet(previous.checked_release()) == repair["fleet"]
    assert sealed(CYCLE)["sha256"] == sha256(render(PREVIOUS.read_bytes())).hexdigest()
    latest230.install(seven_status)
    earlier230.install(seven_status)
    runpy.run_path(str(CYCLE), run_name="__main__")
