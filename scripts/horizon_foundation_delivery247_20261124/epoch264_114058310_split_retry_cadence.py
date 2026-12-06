"""Register the epoch 264 recorder retry in the Foundation observation cycle."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch264-114058310-split-v1.py"
PREVIOUS_CYCLE_SHA = "bb278d2b7539dc2277d8433174e0baaf57b962b858415888c65c35ed955cce70"
PREVIOUS_BINDING = CONTROL / "epoch264_114058310_split_cadence.py"
PREVIOUS_BINDING_SHA = "17c08b1995b266afbf5826d146b875a6ab21523d608839e69ba98b4001b14895"
CYCLE = CONTROL / "cycle-epoch264-114058310-split-v2.py"
RELEASE = BASE / "horizon264-114058310-split-fleet-v2/acceptance.json"
VERSION = "epoch264-114058310-split-v2"
STATE = BASE / "horizon264-114058310-split-v2"
UNIT = "horizon-qualify-264-114058310-split-v2.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-264-114058310-split-v2")
KIND = "epoch264-private-114058310-split-window"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch264_114058310_split_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch264-114058310-split-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    predecessor = previous.checked_release()
    assert release["previous_fleet"] == predecessor["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json")
    assert release["preflight"] == sealed(STATE / "preflight.json")
    assert release["admission_authorized"] is release["publication_authorized"] is False
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch264-114058310-split-fleet-shadow-v1"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "collector", "build", "profile", "preflight"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert release["launcher"] == sealed(Path(release["launcher"]["path"]))
    return release


def install_meter(meter):
    original_paths = meter.attempt_paths
    original_profile_path = meter.profile_path
    original_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (264, STATE.name, KIND)
    meter.ATTEMPTS += (VERSION,)

    def attempt_paths(version):
        return (UNIT, STATE, ROOT) if version == VERSION else original_paths(version)

    def profile_path(state, version):
        if version == VERSION:
            assert state == STATE
            return state / "profile.json"
        return original_profile_path(state, version)

    def registration(version):
        row = original_registration(version)
        if version != VERSION or row is None:
            return row
        registration_ref, launch = row
        release = checked_release()
        assert launch["unit"] == UNIT and launch["profile"] == release["profile"]
        admission = meter.bound(launch["admission"])
        guard = meter.bound(launch["guard_release_fit"])
        assert admission["profile"] == release["profile"] and admission["preflight"] == release["preflight"]
        assert admission["bootstrap_custody"] == launch["bootstrap_custody"]
        assert guard["schema"] == "foundation-epoch264-114058310-split-guard-release-fit-v1"
        assert guard["invocation_id"] == launch["invocation_id"]
        assert guard["roster"] == admission["roster"] and guard["guard_plan"] == launch["guard_plan"]
        assert guard["publication_authorized"] is False
        watcher = meter.bound(meter.sealed(STATE / "terminal-watcher.json"))
        assert watcher["registration"] == registration_ref and watcher["collector"] == release["collector"]
        assert watcher["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.profile_path = profile_path
    meter.registration = registration


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    meter = "split264_114058310.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n'
    native = 'str(T / "epoch264_114058310_split_cadence.py"),\n           "--run-native-binding"'
    inject = '''    split264_release = split264_114058310_retry.checked_release()
    assert publication_handoff.checked_image(split264_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(split264_release["fleet"]))
    if diagnostic296_meter.registration(split264_114058310_retry.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, split264_114058310_retry.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-264recorder-retry-114058310"
'''
    for before, after in (
        (meter, meter + "import epoch264_114058310_split_retry_cadence as split264_114058310_retry\n"
         "split264_114058310_retry.install_meter(diagnostic296_meter)\n"),
        (anchor, inject + anchor),
        (native, 'str(T / "epoch264_114058310_split_retry_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    release = checked_release()
    if sys.argv[1:] == ["run"]:
        import epoch230_99579782_retry_status_cadence as active230
        import epoch230_99556007_closed_status as earlier230
        import epoch230_99563895_closed_status as latest230
        import seven_status

        active230.install()
        earlier230.install(seven_status)
        latest230.install(seven_status)
        runpy.run_path(str(CYCLE), run_name="__main__")
    else:
        assert len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
        import diagnostic296_meter

        install_meter(diagnostic296_meter)
        assert release["previous_binding"]["path"] == str(PREVIOUS_BINDING)
        sys.argv[0] = str(PREVIOUS_BINDING)
        runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")
