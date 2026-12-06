"""Register the epoch 230 cold cursor retry in the Foundation observation cycle."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch296-128229757-adjacent-v3.py"
PREVIOUS_CYCLE_SHA = "d681f9fee4193dd49981a2d2de99ceb9f4ceb9deb21cde7e32afbb12e4d94e70"
PREVIOUS_BINDING = CONTROL / "epoch296_128229757_adjacent_cadence_v3.py"
PREVIOUS_BINDING_SHA = "8de73523dd0ada5db5709cb1121462e0707e1684a0828c531c0e59ba5605e80f"
CYCLE = CONTROL / "cycle-epoch230-99610874-cold-cursor-retry-v2.py"
RELEASE = BASE / "horizon230-99610874-cold-cursor-retry-fleet-v2/acceptance.json"
VERSION = "cold-cursor-retry-230-99610874-split-v2"
STATE = BASE / "horizon230-99610874-cold-cursor-retry-runtime-v2"
UNIT = "horizon-qualify-230-adjacent-99610874-cold-cursor-retry-split-v2.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-cold-cursor-retry-split-v2")
KIND = "epoch230-private-adjacent-99610874-cold-cursor-retry-split-window"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch296_128229757_adjacent_cadence_v3 as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch230-99610874-cold-cursor-retry-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    predecessor = previous.checked_release()
    assert release["previous_fleet"] == predecessor["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json")
    assert release["preflight"] == sealed(STATE / "preflight.json")
    assert release["admission_authorized"] is release["publication_authorized"] is False
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch230-99610874-cold-cursor-retry-fleet-shadow-v1"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "collector", "build", "profile", "preflight"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    for name in ("launcher230", "guard_build", "parent_acceptance"):
        assert release[name] == sealed(Path(release[name]["path"]))
    profile = bound(release["profile"])
    assert profile["parent_acceptance"] == release["parent_acceptance"]
    assert len(profile["readonly_bindings"]) == 5
    assert profile["worker"] == bound(release["parent_acceptance"])["worker"]
    assert profile["exact_namespace"] == release["preflight"]
    fixture = bound(profile["startup_fixture"])
    assert fixture["fixture_drained"] and not fixture["actual_historical_worker_started"]
    return release


def install_meter(meter):
    original_paths = meter.attempt_paths
    original_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (230, STATE.name, KIND)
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
        assert guard["schema"] == "foundation-epoch230-99610874-split-guard-release-fit-v1"
        assert guard["invocation_id"] == launch["invocation_id"]
        assert guard["roster"] == admission["roster"] and guard["guard_plan"] == launch["guard_plan"]
        assert guard["publication_authorized"] is False
        startup = meter.bound(guard["startup_release"])
        assert startup["producer"]["producer_invocation_id"] == launch["invocation_id"]
        assert startup["producer"]["main_pid"] == launch["main_pid"]
        assert startup["guard_plan"] == launch["guard_plan"]
        watcher = meter.bound(meter.sealed(STATE / "terminal-watcher.json"))
        assert watcher["registration"] == registration_ref and watcher["artifact"] == release["collector"]
        assert watcher["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    meter = "adjacent296_128229757.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n'
    native = 'str(T / "epoch296_128229757_adjacent_cadence_v3.py"),\n           "--run-native-binding"'
    inject = '''    retry_230_release = retry230_99610874.checked_release()
    assert publication_handoff.checked_image(retry_230_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retry_230_release["fleet"]))
    if diagnostic296_meter.registration(retry230_99610874.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retry230_99610874.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-230coldcursor99610874"
'''
    for before, after in (
        (meter, meter + "import epoch230_99610874_cold_cursor_retry_cadence as retry230_99610874\n"
         "retry230_99610874.install_meter(diagnostic296_meter)\n"),
        (anchor, inject + anchor),
        (native, 'str(T / "epoch230_99610874_cold_cursor_retry_cadence.py"),\n           "--run-native-binding"'),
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
        sys.argv[0] = str(PREVIOUS_BINDING)
        runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")
