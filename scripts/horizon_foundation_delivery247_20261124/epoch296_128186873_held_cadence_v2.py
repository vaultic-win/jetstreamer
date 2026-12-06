"""Enroll the retained epoch 296 replay in the Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = CONTROL / "cycle-epoch231-99911642-v2.py"
CYCLE = CONTROL / "cycle-epoch296-128186873-held-v2.py"
RELEASE = BASE / "horizon296-128186873-held-fleet-v1/release-v2/acceptance.json"
STATE = BASE / "horizon296-codec-window-128186873-held-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-296-codec-window-128186873-held-v1")
UNIT = "horizon-qualify-296-codec-window-128186873-held-v1.service"
VERSION = "codec-window-128186873-held-v1"
KIND = "epoch296-private-codec-window-qualification"
BUILD = BASE / "horizon296-128186873-held-controls-build-v2/output/build.json"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    accepted = bound(sealed(RELEASE))
    assert accepted["schema"] == "foundation-epoch296-128186873-held-fleet-release-v1"
    assert not accepted["publication_authorized"] and not accepted["admission_authorized"]
    assert accepted["previous_cycle"] == sealed(PREVIOUS)
    assert accepted["cycle"] == sealed(CYCLE) and accepted["binding"] == sealed(Path(__file__))
    assert accepted["profile"] == sealed(STATE / "profile.json")
    assert accepted["preflight"] == sealed(STATE / "preflight.json")
    assert accepted["launcher"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert accepted["token_check"] == sealed(STATE / "held-token-access.json")
    token = bound(accepted["token_check"])
    assert token["profile"] == accepted["profile"] and token["qualification_cgroup_drained"]
    assert token["missing_token_refused"] and token["existing_token_reached"]
    assert not token["worker_execution"] and not token["publication_authorized"]
    assert accepted["build"] == sealed(BUILD)
    build = bound(accepted["build"])
    assert build["revision"] == "abc95ea976432138613a13abfabdfe51494e6a07"
    proof = bound(accepted["qualification"])
    assert proof["schema"] == "foundation-epoch296-128186873-held-fleet-shadow-v1"
    assert proof["same_cutoff_equivalent"] and proof["build"] == accepted["build"]
    assert not proof["admission_issued"] and not proof["publication_authorized"]
    for role, artifact in (("fleet", "jetstreamer-r2"), ("roster", "horizon-native262-foundation-roster"),
                           ("collector", "horizon266-overlap-compare")):
        candidate = accepted[role]
        assert candidate == sealed(Path(candidate["path"])) == proof[role]
        assert candidate["sha256"] == build["artifacts"][artifact]
    assert accepted["previous_fleet"] == proof["previous_fleet"]
    return accepted


def install_meter(meter):
    previous_paths = meter.attempt_paths
    previous_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (296, STATE.name, KIND)
    meter.ATTEMPTS += (VERSION,)

    def attempt_paths(version):
        return (UNIT, STATE, ROOT) if version == VERSION else previous_paths(version)

    def registration(version):
        row = previous_registration(version)
        if version != VERSION or row is None:
            return row
        _, launch = row
        release = checked_release()
        assert launch["unit"] == UNIT and launch["profile"] == release["profile"]
        admission = meter.bound(launch["admission"])
        assert admission["profile"] == release["profile"] and admission["preflight"] == release["preflight"]
        guard = meter.bound(launch["guard_release_fit"])
        assert guard["schema"] == "foundation-epoch296-codec-window-guard-release-fit-v1"
        assert launch["invocation_id"] == guard["invocation_id"]
        assert admission["roster"] == guard["roster"] and launch["guard_plan"] == guard["guard_plan"]
        assert not guard["publication_authorized"]
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def render_cycle(raw):
    source = raw.decode()
    meter = "retained231_99911642.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-231guard-cap-repair"\n'
    native = 'str(T / "epoch231_99911642_cadence.py"),\n           "--run-native-binding"'
    for old, new in (
        (meter, meter + "import epoch296_128186873_held_cadence_v2 as held296_128186873\n"
         "held296_128186873.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + '''    held_296_release = held296_128186873.checked_release()
    assert publication_handoff.checked_image(held_296_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(held_296_release["fleet"]))
    if diagnostic296_meter.registration(held296_128186873.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, held296_128186873.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-296held128186873"
'''),
        (native, 'str(T / "epoch296_128186873_held_cadence_v2.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    from epoch258_retry_cadence import sealed

    release = checked_release()
    if sys.argv[1:] == ["run"]:
        import epoch230_99579782_retry_status_cadence as active230
        import epoch230_99556007_closed_status as earlier230
        import epoch230_99563895_closed_status as latest230
        import seven_status

        assert sealed(CYCLE)["sha256"] == sha256(render_cycle(PREVIOUS.read_bytes())).hexdigest()
        active230.install()
        earlier230.install(seven_status)
        latest230.install(seven_status)
        runpy.run_path(str(CYCLE), run_name="__main__")
    else:
        assert len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
        import diagnostic296_meter

        assert release["binding"] == sealed(Path(__file__))
        install_meter(diagnostic296_meter)
        previous_binding = CONTROL / "epoch231_99911642_cadence.py"
        sys.argv[0] = str(previous_binding)
        runpy.run_path(str(previous_binding), run_name="__main__")
