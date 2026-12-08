"""Register the retained epoch 264 window through slot 114,079,612."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch231-99934488-retained-v1.py"
PREVIOUS_CYCLE_SHA = "4c49323e54dec9d11ad9cb097d8d67927c0cccb65f2cafed4477effb269fb96f"
PREVIOUS_BINDING = CONTROL / "epoch231_99934488_retained_cadence.py"
PREVIOUS_BINDING_SHA = "75bfb14340ab497f51be9888f1723b23f09a5743518a71804799842d0fec5643"
CYCLE = CONTROL / "cycle-epoch264-114079612-retained-split-v1.py"
PREVIOUS_RELEASE = BASE / "horizon231-99934488-retained-fleet-v1/acceptance.json"
RELEASE = BASE / "horizon264-114079612-retained-split-fleet-v1/acceptance.json"
VERSION = "264-114079612-retained-split-v1"
STATE = BASE / "horizon264-114079612-retained-split-v1"
UNIT = "horizon-qualify-264-114079612-retained-split-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-264-114079612-retained-split-v1")
KIND = "epoch264-private-114079612-split-window"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch231_99934488_retained_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch264-114079612-retained-split-fleet-release-v1"
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    predecessor = previous.checked_release()
    assert release["previous_release"] == sealed(PREVIOUS_RELEASE)
    assert release["previous_fleet"] == predecessor["fleet"]
    assert release["cycle"] == sealed(CYCLE) and release["binding"] == sealed(Path(__file__))
    assert release["profile"] == sealed(STATE / "profile.json")
    assert release["fixture_support"] == sealed(
        BASE / "horizon264-114079612-retained-split-fixture-tools-v1/fixture_support.py"
    )
    assert release["preflight"] == sealed(STATE / "preflight.json")
    assert release["admission_authorized"] is release["publication_authorized"] is False
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch264-114079612-retained-split-fleet-shadow-v1"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "fleet", "roster", "collector", "build", "profile", "preflight"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    for name in ("launcher", "fixture_support"):
        assert release[name] == sealed(Path(release[name]["path"]))
    profile = bound(release["profile"])
    assert len(profile["readonly_bindings"]) == 7
    assert bound(release["preflight"])["profile"] == release["profile"]
    assert bound(profile["native_cli_qualification"])["read_only_projections"] == 7
    fixture = bound(profile["startup_fixture"])
    assert fixture["fixture_drained"] and not fixture["actual_historical_worker_started"]
    return release


def install_meter(meter):
    original_paths = meter.attempt_paths
    original_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (264, STATE.name, KIND)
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
        assert guard["schema"] == "foundation-epoch264-114079612-split-guard-release-fit-v1"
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
    meter = "retained231_99934488.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n'
    native = 'str(T / "epoch231_99934488_retained_cadence.py"),\n           "--run-native-binding"'
    inject = '''    retained_264_release = retained264_114079612.checked_release()
    assert publication_handoff.checked_image(retained_264_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retained_264_release["fleet"]))
    if diagnostic296_meter.registration(retained264_114079612.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retained264_114079612.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-264retained114079612"
'''
    for before, after in (
        (meter, meter + "import epoch264_114079612_retained_cadence as retained264_114079612\n"
         "retained264_114079612.install_meter(diagnostic296_meter)\n"),
        (anchor, inject + anchor),
        (native, 'str(T / "epoch264_114079612_retained_cadence.py"),\n           "--run-native-binding"'),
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
