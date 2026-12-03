"""Enroll the next retained epoch 229 checkpoint in Foundation's cadence."""

from hashlib import sha256
from pathlib import Path
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch227-98133478-v1.py"
PREVIOUS_SHA = "19e5c52c8860a58f11402c365b988fa89e1cd36254c4589a6c1cf7b4de381f82"
CYCLE = CONTROL / "cycle-epoch229-98978468-v2.py"
RELEASE = BASE / "horizon229-98978468-retained-fleet-v2/acceptance.json"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch227_98133478_cadence as prior

    release = bound(sealed(RELEASE))
    predecessor = prior.checked_release()
    assert release["schema"] == "foundation-epoch229-98978468-retained-fleet-release-v1"
    assert release["previous_cycle"] == predecessor["cycle"] == sealed(PREVIOUS, PREVIOUS_SHA)
    assert release["previous_fleet"] == predecessor["fleet"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["adapter"] == sealed(Path(__file__))
    for key in ("registration", "scope", "profile", "roster", "fleet", "build", "shadow", "launcher"):
        assert release[key] == sealed(Path(release[key]["path"])), key
    assert release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    enrollment = "checkpoint227_98133478.install_route(following227)\n"
    observer = "cfg['diagnostic_replays'] += fourth_repair229.configuration()\n"
    reconcile = "    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n"
    owners = "and not fourth_repair229.owns(r)\n"
    before_close = "            second_repair_before = fourth_repair229.closed_reference()\n"
    await_close = "                    or (second_repair_before is None and fourth_repair229.await_closed_reference())\n"
    binding = 'str(T / "epoch227_98133478_cadence.py"),\n           "--run-native-binding"'
    for before, after in (
        (enrollment, enrollment + "import epoch229_98978468_cadence_v2 as checkpoint229_98978468\n"
         "import epoch229_98978468_registration_v2 as retained_next229\n"),
        (observer, observer + "cfg['diagnostic_replays'] += retained_next229.configuration()\n"),
        (reconcile, '''    retained_next_release = checkpoint229_98978468.checked_release()
    assert publication_handoff.checked_image(retained_next_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retained_next_release["fleet"]))
    retained_next_closed = retained_next229.register(plan)
    retained_next_launch, _ = retained_next229.registration()
    if retained_next_launch is not None:
        cohort += "-22998978468-" + (retained_next_closed or retained_next_launch)["sha256"]
''' + reconcile),
        (owners, "and not fourth_repair229.owns(r) and not retained_next229.owns(r)\n"),
        (before_close, before_close + "            retained_next_before = retained_next229.closed_reference()\n"),
        (await_close, await_close + "                    or (retained_next_before is None and retained_next229.await_closed_reference())\n"),
        (binding, 'str(T / "epoch229_98978468_cadence_v2.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def run_native_binding(previous, version):
    import epoch227_98133478_cadence as prior
    import epoch229_retained98970796_registration as retained
    import epoch229_98978468_registration_v2 as successor

    checked_release()
    original = retained.owns
    try:
        retained.owns = lambda row: original(row) or successor.owns(row)
        prior.run_native_binding(previous, version)
    finally:
        retained.owns = original


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    run_native_binding(*sys.argv[2:])
