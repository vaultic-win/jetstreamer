"""Register the retained epoch 230 window through 99,625,903."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch264-114065309-split-v1.py"
PREVIOUS_CYCLE_SHA = "e4755b2076e625d1ed40663b8f47b86287148849051822620d9db7e6b7b5f362"
PREVIOUS_BINDING = CONTROL / "epoch264_114065309_adjacent_cadence.py"
PREVIOUS_BINDING_SHA = "38c12dbbb2f208feedfc03401328949df06b239d275fc3b2916fadf74480878c"
CYCLE = CONTROL / "cycle-epoch230-99625903-retained-v1.py"
PREVIOUS_RELEASE = BASE / "horizon264-114065309-split-fleet-v1/acceptance.json"
RELEASE = BASE / "horizon230-99625903-retained-fleet-v1/acceptance.json"
VERSION = "retained-230-99625903-split-v1"
STATE = BASE / "horizon230-99625903-retained-runtime-v1"
UNIT = "horizon-qualify-230-retained-99625903-split-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-230-retained-99625903-split-v1")
KIND = "epoch230-private-retained-99625903-split-window"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch264_114065309_adjacent_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch230-99625903-retained-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    predecessor = previous.checked_release()
    assert release["previous_release"] == sealed(PREVIOUS_RELEASE)
    assert release["previous_fleet"] == predecessor["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json")
    assert release["preflight"] == sealed(STATE / "exact-namespace-preflight.json")
    assert release["admission_authorized"] is release["publication_authorized"] is False
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch230-99625903-retained-fleet-shadow-v1"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "collector", "build", "profile", "preflight"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    for name in ("launcher230", "guard_deployment", "parent_acceptance"):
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
        assert guard["schema"] == "foundation-epoch230-99625903-split-guard-release-fit-v1"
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
    meter = "adjacent264_114065309.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n'
    native = 'str(T / "epoch264_114065309_adjacent_cadence.py"),\n           "--run-native-binding"'
    inject = '''    retained_230_release = retained230_99625903.checked_release()
    assert publication_handoff.checked_image(retained_230_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retained_230_release["fleet"]))
    if diagnostic296_meter.registration(retained230_99625903.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retained230_99625903.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-230retained99625903"
'''
    for before, after in (
        (meter, meter + "import epoch230_99625903_retained_cadence as retained230_99625903\n"
         "retained230_99625903.install_meter(diagnostic296_meter)\n"),
        (anchor, inject + anchor),
        (native, 'str(T / "epoch230_99625903_retained_cadence.py"),\n           "--run-native-binding"'),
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

        import epoch296_128287189_direct_split_cadence as prior

        incumbent = prior.previous.previous.incumbent_module()
        existing = runpy.run_path(str(incumbent.ENTRY))
        baseline = existing["checked_release"]()
        existing["prior"]["active_sample"](existing["ops"], baseline | {"roster": release["roster"]})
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
