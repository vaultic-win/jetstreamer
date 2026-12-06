"""Enroll encrypted custody for Foundation's retained epoch 266 seam archive."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch296-128186873-held-v2.py"
CYCLE = CONTROL / "cycle-epoch266-115063169-custody-v1.py"
RELEASE = BASE / "horizon266-115063169-custody-fleet-v1/acceptance.json"
UNIT = "foundation-266-115063169-archive-custody-v1.service"
BUILD = BASE / "horizon266-115063169-custody-controls-build-v1/output/build.json"


def checked_release():
    import epoch296_128186873_held_cadence_v2 as previous
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    accepted = bound(sealed(RELEASE))
    assert accepted["schema"] == "foundation-epoch266-115063169-custody-fleet-release-v1"
    assert accepted["publication_authorized"] is accepted["retirement_authorized"] is False
    assert accepted["previous_cycle"] == sealed(PREVIOUS)
    assert accepted["previous_release"] == sealed(previous.RELEASE)
    assert accepted["previous_fleet"] == previous.checked_release()["fleet"]
    assert accepted["cycle"] == sealed(CYCLE) and accepted["binding"] == sealed(Path(__file__))
    assert accepted["build"] == sealed(BUILD)
    build = bound(accepted["build"])
    assert build["revision"] == "805dd8c76944989a1f389ff136891e03282ba7d4"
    proof = bound(accepted["qualification"])
    assert proof["schema"] == "foundation-epoch266-115063169-custody-fleet-shadow-v1"
    assert proof["same_cutoff_equivalent"] and proof["build"] == accepted["build"]
    assert proof["previous_fleet"] == accepted["previous_fleet"]
    assert proof["admission_issued"] is proof["publication_authorized"] is False
    for role, artifact in (("fleet", "jetstreamer-r2"), ("roster", "horizon-native262-foundation-roster"),
                           ("collector", "horizon266-overlap-compare")):
        candidate = accepted[role]
        assert candidate == sealed(Path(candidate["path"])) == proof[role]
        assert candidate["sha256"] == build["artifacts"][artifact]
    return accepted


def render_cycle(raw):
    source = raw.decode()
    anchor = '    cohort += "-296held128186873"\n'
    assert source.count(anchor) == 1
    source = source.replace(anchor, anchor + '''    import epoch266_115063169_custody_cadence as seam_custody
    custody_release = seam_custody.checked_release()
    assert publication_handoff.checked_image(custody_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(custody_release["fleet"]))
    if seam_custody.UNIT not in plan["tracked_units"]:
        plan["tracked_units"].append(seam_custody.UNIT)
    cohort += "-266custody115063169"
''')
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__ and sys.argv[1:] == ["run"]
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    import epoch230_99579782_retry_status_cadence as active230
    import epoch230_99556007_closed_status as earlier230
    import epoch230_99563895_closed_status as latest230
    from epoch258_retry_cadence import sealed
    import seven_status

    checked_release()
    assert sealed(CYCLE)["sha256"] == sha256(render_cycle(PREVIOUS.read_bytes())).hexdigest()
    active230.install()
    earlier230.install(seven_status)
    latest230.install(seven_status)
    runpy.run_path(str(CYCLE), run_name="__main__")
