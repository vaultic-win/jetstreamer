"""Enroll the split-storage epoch 230 adjacent window in the existing Foundation cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch231-99919374-repair-v1.py"
PREVIOUS_CYCLE_SHA = "a27b9c86c59447d97789d68d45c01faf04c5976811e205fe34df1f9ae8883d08"
PREVIOUS_BINDING = CONTROL / "epoch231_99919374_repair_cadence.py"
PREVIOUS_BINDING_SHA = "21bd2411a588f0ef9fd54a9c082742324868298d51b0586b20187879458906d3"
CYCLE = CONTROL / "cycle-epoch230-99610874-trace-v1.py"
RELEASE = BASE / "horizon230-99610874-trace-fleet-v1/acceptance.json"
VERSION = "trace-230-99610874-split-v1"
STATE = BASE / "horizon230-99610874-trace-runtime-v1"
UNIT = "horizon-qualify-230-adjacent-99610874-trace-split-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-adjacent-99610874-trace-split-v1")
KIND = "epoch230-private-adjacent-99610874-trace-split-window"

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
        _, launch = row
        profile = meter.sealed(STATE / "profile.json")
        preflight = meter.sealed(STATE / "preflight.json")
        release = checked_release()
        assert profile == release["profile"] and preflight == release["preflight"]
        assert launch["unit"] == UNIT and launch["profile"] == profile
        admission = meter.bound(launch["admission"])
        assert admission["preflight"] == preflight and admission["profile"] == profile
        guarded = meter.bound(launch["guard_release_fit"])
        assert guarded["schema"] == "foundation-epoch230-99610874-split-guard-release-fit-v1"
        assert guarded["invocation_id"] == launch["invocation_id"]
        assert guarded["roster"] == admission["roster"] and guarded["guard_plan"] == launch["guard_plan"]
        assert guarded["publication_authorized"] is False
        startup = meter.bound(guarded["startup_release"])
        assert startup["producer"]["producer_invocation_id"] == launch["invocation_id"]
        assert startup["producer"]["main_pid"] == launch["main_pid"]
        assert startup["guard_plan"] == launch["guard_plan"]
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch231_99919374_repair_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch230-99610874-trace-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json")
    assert release["preflight"] == sealed(STATE / "preflight.json")
    assert release["launcher230"] == sealed(RELEASE.parent / "epoch230_99587581_adjacent_launch.py")
    fixture = bound(bound(release["profile"])["startup_fixture"])
    assert fixture["fixture_drained"] and not fixture["actual_historical_worker_started"]
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch230-99610874-trace-fleet-shadow-v1"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "collector", "build"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    assert qualification["profile"] == sealed(Path(qualification["profile"]["path"]))
    assert release["profile"]["sha256"] == qualification["profile"]["sha256"]
    assert release["preflight"]["sha256"] == bound(release["profile"])["exact_namespace"]["sha256"]
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    meter = "repaired231_99919374.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n'
    native = 'str(T / "epoch231_99919374_repair_cadence.py"),\n           "--run-native-binding"'
    inject = '''    adjacent_230_release = trace230_99610874.checked_release()
    assert publication_handoff.checked_image(adjacent_230_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(adjacent_230_release["fleet"]))
    if diagnostic296_meter.registration(trace230_99610874.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, trace230_99610874.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-230trace99610874"
'''
    for before, after in (
        (meter, meter + "import epoch230_99610874_trace_cadence as trace230_99610874\n"
         "trace230_99610874.install_meter(diagnostic296_meter)\n"),
        (anchor, inject + anchor),
        (native, 'str(T / "epoch230_99610874_trace_cadence.py"),\n           "--run-native-binding"'),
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
