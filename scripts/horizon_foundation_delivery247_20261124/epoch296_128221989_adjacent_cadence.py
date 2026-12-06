"""Register the adjacent epoch 296 window in the Foundation observation cycle."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch230-99610874-trace-recovery-v2.py"
PREVIOUS_CYCLE_SHA = "1ce3dee7434052132a0f87aca43c21a6554b3b18955328936a906a6a2ae96add"
PREVIOUS_BINDING = CONTROL / "epoch230_99610874_trace_recovery_cadence_v2.py"
PREVIOUS_BINDING_SHA = "da75e9d72934c67441dfc2dc3d38fc50352bc11d9c5ee6d6c84f91d63a787412"
CYCLE = CONTROL / "cycle-epoch296-128221989-adjacent-v1.py"
RELEASE = BASE / "horizon296-128221989-adjacent-fleet-v1/acceptance.json"
VERSION = "codec-window-128221989-adjacent-v1"
STATE = BASE / f"horizon296-{VERSION}"
UNIT = f"horizon-qualify-296-{VERSION}.service"
ROOT = Path(f"/home/ubuntu/.jetstreamer-private/qualification-296-{VERSION}")
KIND = "epoch296-private-codec-window-qualification"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch230_99610874_trace_recovery_cadence_v2 as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch296-128221989-adjacent-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    predecessor = previous.checked_release()
    assert release["previous_fleet"] == predecessor["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json")
    assert release["preflight"] == sealed(STATE / "preflight.json")
    assert release["admission_authorized"] is release["publication_authorized"] is False
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch296-128221989-adjacent-fleet-shadow-v1"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "collector", "build", "profile", "preflight"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    for name in ("launcher", "guard_adapter", "overlap_module"):
        assert release[name] == sealed(Path(release[name]["path"]))
    return release


def install_meter(meter):
    original_paths = meter.attempt_paths
    original_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (296, STATE.name, KIND)
    meter.ATTEMPTS += (VERSION,)

    def attempt_paths(version):
        return (UNIT, STATE, ROOT) if version == VERSION else original_paths(version)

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
        watcher = meter.bound(meter.sealed(STATE / "terminal-watcher.json"))
        assert watcher["registration"] == registration_ref and watcher["collector"] == release["collector"]
        assert watcher["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    meter = "trace230_99610874.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n'
    native = 'str(T / "epoch230_99610874_trace_cadence.py"),\n           "--run-native-binding"'
    inject = '''    adjacent_296_release = adjacent296_128221989.checked_release()
    assert publication_handoff.checked_image(adjacent_296_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(adjacent_296_release["fleet"]))
    if diagnostic296_meter.registration(adjacent296_128221989.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, adjacent296_128221989.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-296adjacent128221989"
'''
    for before, after in (
        (meter, meter + "import epoch296_128221989_adjacent_cadence as adjacent296_128221989\n"
         "adjacent296_128221989.install_meter(diagnostic296_meter)\n"),
        (anchor, inject + anchor),
        (native, 'str(T / "epoch296_128221989_adjacent_cadence.py"),\n           "--run-native-binding"'),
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
        import epoch230_99610874_trace_recovery_cadence_v2 as previous

        predecessor = previous.checked_release()
        assert release["previous_binding"]["path"] == str(PREVIOUS_BINDING)
        native = predecessor["previous_binding"]["path"]
        sys.argv[0] = native
        runpy.run_path(native, run_name="__main__")
