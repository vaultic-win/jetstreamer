"""Enroll the retained epoch 231 window in the standing Foundation observer."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS_CYCLE = CONTROL / "cycle-epoch264-114072666-retained-split-v1.py"
PREVIOUS_CYCLE_SHA = "ea04e5a46da7e91e97077c1e5d129a0a9a039af21ee9079f978eec3682993549"
PREVIOUS_BINDING = CONTROL / "epoch264_114072666_retained_cadence.py"
PREVIOUS_NATIVE = CONTROL / "epoch264_114072666_adjacent_cadence.py"
PREVIOUS_RELEASE = BASE / "horizon264-114072666-retained-split-fleet-v1/acceptance.json"
RECOVERY = BASE / "horizon264-v846-fleet-validation-recovery-v1"
CYCLE = CONTROL / "cycle-epoch231-99934488-retained-v1.py"
RELEASE = BASE / "horizon231-99934488-retained-fleet-v1/acceptance.json"
STATE = BASE / "horizon231-99934488-retained-runtime-v1"
VERSION = "epoch231-99934488-retained-v1"
UNIT = "horizon-qualify-checkpoint-continuation-231-99934488-retained-v1.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99934488-retained-v1")
KIND = "epoch231-private-hourly-checkpoint"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    import epoch264_114072666_adjacent_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch231-99934488-retained-fleet-release-v1"
    assert release["binding"] == sealed(Path(__file__))
    assert release["previous_release"] == sealed(PREVIOUS_RELEASE)
    assert release["previous_binding"] == sealed(PREVIOUS_BINDING)
    assert release["previous_cycle"] == sealed(PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert release["cycle"] == sealed(CYCLE)
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    installed = bound(sealed(RECOVERY / "installed.json"))
    assert installed["alias"] == sealed(PREVIOUS_NATIVE)
    assert release["publication_authorized"] is release["admission_authorized"] is False

    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch231-99934488-retained-controls-shadow-v1"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["baseline_image"] == release["previous_fleet"]
    assert qualification["publication_authorized"] is qualification["admission_issued"] is False
    assert qualification["build"] == release["build"]
    for key, name in (("fleet", "jetstreamer-r2"), ("roster", "horizon-native262-foundation-roster"),
                      ("collector", "horizon266-overlap-compare")):
        assert release[key] == qualification["artifacts"][name] == sealed(Path(release[key]["path"]))
    assert release["preflight"] == qualification["preflight"] == sealed(STATE / "preflight.json")
    preflight = bound(release["preflight"])
    assert preflight["profile"] == release["profile"] == sealed(STATE / "profile.json")
    assert release["token"] == sealed(STATE / "token-access-validation.json")
    token = bound(release["token"])
    assert token["cgroup_drained"] and not token["worker_execution"]
    assert token["guard_qualification"] == preflight["guard_qualification"]
    assert tuple(token["observed"][key] for key in ("missing", "stale", "matching")) == (1, 1, 0)
    assert release["launcher"] == sealed(Path(release["launcher"]["path"]))
    return release


def install_meter(meter):
    original_paths = meter.attempt_paths
    original_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (231, STATE.name, KIND)
    meter.ATTEMPTS += (VERSION,)

    def attempt_paths(version):
        return (UNIT, STATE, ROOT) if version == VERSION else original_paths(version)

    def registration(version):
        row = original_registration(version)
        if version != VERSION or row is None:
            return row
        reference, launch = row
        release = checked_release()
        assert launch["unit"] == UNIT and launch["profile"] == release["profile"]
        admission = meter.bound(launch["admission"])
        assert admission["preflight"] == release["preflight"] and admission["profile"] == release["profile"]
        guard = meter.bound(launch["guard_release_fit"])
        assert guard["schema"] == "foundation-epoch231-hourly-guard-release-fit-v1"
        assert guard["invocation_id"] == launch["invocation_id"]
        assert guard["roster"] == admission["roster"] and guard["guard_plan"] == launch["guard_plan"]
        assert guard["publication_authorized"] is False
        watcher = meter.bound(meter.sealed(STATE / "terminal-watcher.json"))
        assert watcher["registration"] == reference
        assert watcher["artifact"] == release["collector"] and watcher["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def render_cycle(raw):
    assert sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    source = raw.decode()
    meter = "retained264_114072666.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n'
    native = 'str(T / "epoch264_114072666_adjacent_cadence.py"),\n           "--run-native-binding"'
    inject = """    retained_231_release = retained231_99934488.checked_release()
    assert publication_handoff.checked_image(retained_231_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retained_231_release["fleet"]))
    if diagnostic296_meter.registration(retained231_99934488.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retained231_99934488.VERSION,
                                             ordinary_replay=False, include_focused=True)
    cohort += "-231retained99934488"
"""
    for before, after in (
        (meter, meter + "import epoch231_99934488_retained_cadence as retained231_99934488\n"
         "retained231_99934488.install_meter(diagnostic296_meter)\n"),
        (anchor, inject + anchor),
        (native, 'str(T / "epoch231_99934488_retained_cadence.py"),\n           "--run-native-binding"'),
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
        import epoch296_128287189_direct_split_cadence as prior
        import seven_status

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
