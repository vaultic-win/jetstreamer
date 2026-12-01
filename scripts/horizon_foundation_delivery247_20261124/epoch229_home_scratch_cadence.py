"""Enroll the epoch 229 disk-backed replay in the existing Foundation cadence."""

import hashlib
from pathlib import Path
import sys


BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PRIOR = BASE / "horizon227-checkpoint-98103492-fleet-v1/acceptance.json"
PRIOR_CYCLE = CONTROL / "cycle-epoch227-98103492-checkpoint-v1.py"
PRIOR_CYCLE_SHA = "430494d6a7919c525bf335a788585835fede0e443a53356d12266a22ea510efb"
REGISTRATION = CONTROL / "epoch229_home_scratch_registration.py"
PRIOR_REGISTRATION_SHA = "09bc10317f9a7c29c4671ba4b888ffd2876f8e5f4c4360585e8df664a6e027ad"
CYCLE = CONTROL / "cycle-epoch229-98955115-home-scratch-v1.py"
RELEASE = BASE / "horizon229-98955115-home-scratch-fleet-v1/acceptance.json"


def once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def render_registration(raw):
    assert hashlib.sha256(raw).hexdigest() == PRIOR_REGISTRATION_SHA
    text = raw.decode()
    for old, new in (
        ("horizon229-98947168-scratch96-production-v1", "horizon229-98955115-home-scratch-production-v1"),
        ("horizon-qualify-229-hourly-compact-transaction-demotion-98947168-scratch96-v1",
         "horizon-qualify-229-hourly-98955115-home-scratch-v1"),
        ("qualification-229-hourly-compact-transaction-demotion-98947168-scratch96-v1",
         "qualification-229-hourly-98955115-home-scratch-v1"),
        ("horizon229-98947168-scratch96-fleet-v1", "horizon229-98955115-home-scratch-fleet-v1"),
        ("qa-229-hourly-98947168-scratch96-controller-v1", "qa-229-hourly-98955115-home-scratch-controller-v1"),
        ("98947808)", "98955115)"),
        ("Compare all four signed Bank boundary pairs, including slot 98947169, then verify the terminal checkpoint.",
         "Replay through slot 98955115 under the whole-tree guard, including the verified predecessor checkpoint."),
    ):
        text = once(text, old, new)
    old_guard = "horizon-229-hourly-transaction-demotion-98947168-scratch96-protective-v1"
    assert text.count(old_guard) == 2
    text = text.replace(old_guard, "horizon-229-hourly-98955115-home-scratch-protective-v1")
    compile(text, str(REGISTRATION), "exec")
    return text.encode()


def render_cycle(raw):
    assert hashlib.sha256(raw).hexdigest() == PRIOR_CYCLE_SHA
    text = raw.decode()
    anchor = "successor227.checked_release()\nimport epoch258_delivery_cadence"
    text = once(text, anchor, """successor227.checked_release()
import epoch229_home_scratch_cadence as disk229
import epoch229_home_scratch_registration as seventh229
disk229.checked_release()
import epoch258_delivery_cadence""")
    anchor = "cfg['diagnostic_replays'] += successor227.configuration()\n"
    text = once(text, anchor, anchor + "cfg['diagnostic_replays'] += seventh229.configuration()\n")
    anchor = "    active_private_intervals = set()\n"
    text = once(text, anchor, """    disk229_release = disk229.checked_release()
    assert publication_handoff.checked_image(disk229_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(disk229_release["fleet"]))
    seventh_closed = seventh229.register(plan)
    seventh_launch, _ = seventh229.registration()
    add(plan["gates"]["229"], sealed_226_file(disk229.RELEASE))
    if seventh_launch:
        cohort += "-22998955115-" + (seventh_closed or seventh_launch)["sha256"]
""" + anchor)
    text = once(text, "and not sixth229.owns(r)", "and not sixth229.owns(r) and not seventh229.owns(r)")
    anchor = "            successor_before = successor227.closed_reference()\n"
    text = once(text, anchor, anchor + "            seventh_before = seventh229.closed_reference()\n")
    anchor = "                    or (successor_before is None and successor227.await_closed_reference())"
    text = once(text, anchor, anchor + "\n                    or (seventh_before is None and seventh229.await_closed_reference())")
    text = once(text, '    cmd = [sys.executable, "-B", successor227.__file__,',
                '    cmd = [sys.executable, "-B", disk229.__file__,')
    compile(text, str(CYCLE), "exec")
    return text.encode()


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch227_successor_cadence as successor

    previous = successor.checked_release()
    row = bound(sealed(RELEASE))
    assert row["schema"] == "foundation-epoch229-home-scratch-fleet-release-v1"
    assert row["previous_release"] == sealed(PRIOR)
    assert row["previous_cycle"] == previous["cycle"] == sealed(PRIOR_CYCLE, PRIOR_CYCLE_SHA)
    assert row["previous_fleet"] == previous["fleet"] and row["observer"] == previous["observer"]
    assert row["cycle"] == sealed(CYCLE) and row["adapter"] == sealed(Path(__file__))
    assert row["registration"] == sealed(REGISTRATION)
    assert row["admission_authorized"] is False and row["publication_authorized"] is False
    return row


def run_native_binding(previous_binding, version):
    import epoch227_successor_cadence as successor
    import epoch229_boundary_registration as sixth
    import epoch229_home_scratch_registration as seventh

    checked_release()
    original = sixth.owns
    try:
        sixth.owns = lambda row: original(row) or seventh.owns(row)
        successor.run_native_binding(previous_binding, version)
    finally:
        sixth.owns = original


if __name__ == "__main__":
    assert len(sys.argv) == 4 and __debug__
    action, origin, output = sys.argv[1:]
    if action == "--run-native-binding":
        run_native_binding(origin, output)
    else:
        render = {"--cycle": render_cycle, "--registration": render_registration}[action]
        with Path(output).open("xb") as stream:
            stream.write(render(Path(origin).read_bytes()))
