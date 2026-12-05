"""Use the qualified epoch 231 guard scope in subsequent Foundation observations."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch231-99911642-v1.py"
CYCLE = CONTROL / "cycle-epoch231-99911642-v2.py"
REPAIR = BASE / "horizon231-99911642-fleet-cap-repair-v1/saved-observation-recovery.json"


def checked_fleet(original):
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    recovery = bound(sealed(REPAIR))
    build = bound(recovery["build"])
    assert recovery["schema"] == "foundation-epoch231-99911642-saved-observation-recovery-v1"
    assert not recovery["publication_authorized"]
    plan = bound(recovery["plan"])
    assert (plan["first_epoch"], plan["last_epoch"]) == (201, 300)
    assert plan["observer"] == recovery["observer"]
    assert build["revision"] == "059d77e9a37d2024b0abeabdcbdc53813d2005f6"
    assert build["regression_test_passed"] and not build["publication_authorized"]
    admission = bound(build["launch_admission"])
    prior = bound(admission["fleet"])
    assert prior == original
    assert original["cycle"] == sealed(PREVIOUS)
    assert recovery["image"] == build["image"] == sealed(Path(build["image"]["path"]))
    return recovery["image"]


def render_cycle(raw):
    source = raw.decode()
    anchor = '    cohort += "-231retained99911642"\n'
    assert source.count(anchor) == 1
    source = source.replace(anchor, anchor + '''    import epoch231_99911642_fleet_repair as cap_repair231
    fleet_image = Path(publication_handoff.checked_image(cap_repair231.checked_fleet(retained_231_release)))
    cohort += "-231guard-cap-repair"
    original_output = Path(plan["output"])
    plan["output"] = str(original_output.with_name(original_output.stem + "-231-cap-repair.json"))
''')
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__ and sys.argv[1:] == ["run"]
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    import epoch230_99579782_retry_status_cadence as active230
    import epoch230_99556007_closed_status as earlier230
    import epoch230_99563895_closed_status as latest230
    import epoch231_99911642_cadence as previous
    import seven_status
    from epoch258_retry_cadence import sealed

    checked_fleet(previous.checked_release())
    assert sealed(CYCLE)["sha256"] == sha256(render_cycle(PREVIOUS.read_bytes())).hexdigest()
    active230.install()
    earlier230.install(seven_status)
    latest230.install(seven_status)
    runpy.run_path(str(CYCLE), run_name="__main__")
