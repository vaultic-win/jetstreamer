"""Register the adjacent epoch 296 window in the Foundation observation cycle."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch230-99595323-adjacent-v1.py"
PREVIOUS_CYCLE_SHA = "5b7c71ba600dc7785b0f5f0ce3dc79abf97cb311d4c7fb394394ade0009795c2"
PREVIOUS_BINDING = CONTROL / "epoch230_99595323_adjacent_cadence.py"
PREVIOUS_BINDING_SHA = "34dd60ebf43dac735dc1ba922a6a24c655f29ff2ab71a8283b220ee0e3b934b2"
CYCLE = CONTROL / "cycle-epoch296-128199943-adjacent-v5.py"
RELEASE = BASE / "horizon296-128199943-adjacent-fleet-v5/acceptance.json"
VERSION = "codec-window-128199943-adjacent-v1"
STATE = BASE / f"horizon296-{VERSION}"
UNIT = f"horizon-qualify-296-{VERSION}.service"
ROOT = Path(f"/home/ubuntu/.jetstreamer-private/qualification-296-{VERSION}")
KIND = "epoch296-private-codec-window-qualification"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch230_99595323_adjacent_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch296-128199943-adjacent-fleet-release-v1"
    original = bound(sealed(BASE / "horizon296-128199943-adjacent-fleet-v3/acceptance.json"))
    unchanged = ("previous_cycle", "previous_binding", "previous_fleet", "fleet", "roster", "collector",
                 "build", "profile", "preflight", "qualification", "launcher", "guard_adapter", "overlap_module")
    assert all(release[key] == original[key] for key in unchanged)
    recovery = bound(release["terminal_watcher_recovery"])
    assert recovery["registration"] == sealed(STATE / "cadence-registration.json")
    assert recovery["original_collector"] == original["collector"]
    assert recovery["publication_authorized"] is False
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile-104G-native.json")
    assert release["preflight"] == sealed(STATE / "preflight-104G-native.json")
    assert release["admission_authorized"] is release["publication_authorized"] is False
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch296-128199943-adjacent-fleet-shadow-v1"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "collector", "build", "profile", "preflight"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    for name in ("launcher", "guard_adapter", "overlap_module"):
        assert release[name] == sealed(Path(release[name]["path"]))
    return release


def install_meter(meter):
    original_paths = meter.attempt_paths
    original_profile_path = meter.profile_path
    original_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (296, STATE.name, KIND)
    meter.ATTEMPTS += (VERSION,)

    def attempt_paths(version):
        return (UNIT, STATE, ROOT) if version == VERSION else original_paths(version)

    def profile_path(state, version):
        return STATE / "profile-104G-native.json" if version == VERSION else original_profile_path(state, version)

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
        assert guard["schema"] == "foundation-epoch296-codec-window-guard-release-fit-v1"
        assert guard["invocation_id"] == launch["invocation_id"]
        assert guard["roster"] == admission["roster"] and guard["guard_plan"] == launch["guard_plan"]
        assert guard["publication_authorized"] is False
        recovery = meter.bound(release["terminal_watcher_recovery"])
        assert recovery["registration"] == registration_ref
        watcher_path = STATE / "terminal-watcher.json"
        if watcher_path.is_file():
            watcher = meter.bound(meter.sealed(watcher_path))
            correction = meter.bound(watcher["correction"])
            assert watcher["registration"] == registration_ref == correction["registration"]
            assert watcher["collector"] == correction["collector"]
            assert correction["original_collector"] == recovery["original_collector"]
            assert correction["publication_authorized"] is watcher["publication_authorized"] is False
        else:
            assert recovery["watcher_absent_at_capture"] and recovery["guard_live_at_capture"]
            assert not (STATE / "terminal.json").exists()
        return row

    meter.attempt_paths = attempt_paths
    meter.profile_path = profile_path
    meter.registration = registration


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    meter = "adjacent230_99595323.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n'
    native = 'str(T / "epoch230_99595323_adjacent_cadence.py"),\n           "--run-native-binding"'
    inject = '''    adjacent_296_release = adjacent296_128199943.checked_release()
    assert publication_handoff.checked_image(adjacent_296_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(adjacent_296_release["fleet"]))
    if diagnostic296_meter.registration(adjacent296_128199943.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, adjacent296_128199943.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-296adjacent128199943"
'''
    for before, after in (
        (meter, meter + "import epoch296_128199943_adjacent_cadence_v5 as adjacent296_128199943\n"
         "adjacent296_128199943.install_meter(diagnostic296_meter)\n"),
        (anchor, inject + anchor),
        (native, 'str(T / "epoch296_128199943_adjacent_cadence_v5.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


if __name__ == "__main__":
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    checked_release()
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
        sys.argv[0] = str(PREVIOUS_BINDING)
        runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")
