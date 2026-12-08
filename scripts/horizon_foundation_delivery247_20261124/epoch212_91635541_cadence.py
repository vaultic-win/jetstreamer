"""Register the corrected retained epoch 212 replay with the standing Foundation cadence."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon212-91635541-retained-fleet-v1/acceptance.json"
CYCLE = CONTROL / "cycle-epoch212-91635541-v1.py"
PREVIOUS = BASE / "horizon296-v4-native-roster-release-v1/acceptance.json"
STATE = BASE / "horizon212-hourly-91635541-runtime-v1"
PROFILE = STATE / "profile.json"
PREFLIGHT = STATE / "preflight.json"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-212-hourly-91635541-v1")
UNIT = "horizon-qualify-212-hourly-91635541-v1.service"
VERSION = "hourly-212-91635541-v1"
KIND = "epoch212-private-retained-hourly-overlap"
SCHEMA = "foundation-epoch212-91635541-retained-fleet-release-v1"

def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import foundation_296_v4_roster_cadence as predecessor

    prior = predecessor.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == SCHEMA
    assert release["admission_authorized"] is release["publication_authorized"] is False
    assert release["previous_release"] == sealed(PREVIOUS)
    assert release["previous_binding"] == prior["binding"] and release["previous_fleet"] == prior["fleet"]
    assert release["previous_roster"] == prior["roster"]
    assert release["binding"] == sealed(Path(__file__)) == release["cadence_entry"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["profile"] == sealed(PROFILE) and release["preflight"] == sealed(PREFLIGHT)
    assert release["file_cache"] == prior["file_cache"] == sealed(Path(prior["file_cache"]["path"]))
    qualification = bound(release["qualification"])
    assert qualification["same_cutoff_equivalent"] and qualification["previous_release"] == release["previous_release"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for key in ("fleet", "roster", "collector", "profile", "preflight", "build_drain", "launcher"):
        assert release[key] == qualification[key] == sealed(Path(release[key]["path"])), key
    return release


def install_meter(meter, release):
    if not (STATE / "cadence-registration.json").is_file():
        return
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    original_paths, original_profile, original_registration = (
        meter.attempt_paths, meter.profile_path, meter.registration)
    meter.FOCUSED[VERSION] = (212, STATE.name, KIND)
    meter.ATTEMPTS += (VERSION,)

    def attempt_paths(version):
        return (UNIT, STATE, ROOT) if version == VERSION else original_paths(version)

    def profile_path(state, version):
        return PROFILE if version == VERSION else original_profile(state, version)

    def registration(version):
        row = original_registration(version)
        if version != VERSION or row is None:
            return row
        reference, launch = row
        assert launch["profile"] == release["profile"]
        admission = meter.bound(launch["admission"])
        assert admission["preflight"] == release["preflight"]
        guard_fit = meter.bound(launch["guard_release_fit"])
        assert guard_fit["schema"] == "foundation-epoch212-hourly-guard-release-fit-v1"
        assert guard_fit["roster"] == admission["roster"] and guard_fit["guard_plan"] == launch["guard_plan"]
        assert guard_fit["invocation_id"] == launch["invocation_id"] and guard_fit["publication_authorized"] is False
        assert guard_fit["fit"]["disk_margin_bytes"] >= 0
        assert guard_fit["fit"]["live_memory_margin_bytes"] >= 0
        watcher = meter.bound(meter.sealed(STATE / "terminal-watcher.json"))
        assert watcher["registration"] == reference and watcher["artifact"] == release["collector"]
        assert watcher["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.profile_path = profile_path
    meter.registration = registration


def render_cycle(previous, raw):
    assert sha256(raw).hexdigest() == previous["cycle"]["sha256"]
    source = raw.decode()
    import_marker = "disk230_binding.install_meter(diagnostic296_meter, disk230_binding.checked_release())\n"
    cohort = "    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n"
    native = 'str(T / "epoch230_99633916_disk_cadence.py"),\n           "--run-native-binding"'
    inject = """    replay212_release = replay212_binding.checked_release()
    assert publication_handoff.checked_image(replay212_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(replay212_release["fleet"]))
    if replay212_binding.VERSION in diagnostic296_meter.ATTEMPTS:
        diagnostic296_meter.register_attempt(plan, replay212_binding.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-epoch212-91635541"
"""
    for before, after in (
        (import_marker, import_marker
         + "import epoch212_91635541_cadence as replay212_binding\n"
         + "replay212_binding.install_meter(diagnostic296_meter, replay212_binding.checked_release())\n"),
        (cohort, inject + cohort),
        (native, 'str(T / "epoch212_91635541_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def main():
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    release = checked_release()
    if sys.argv[1:] == ["run"]:
        import cadence_file_cache
        import epoch230_99579782_retry_status_cadence as active230
        import epoch230_99556007_closed_status as earlier230
        import epoch230_99563895_closed_status as latest230
        import epoch296_128287189_direct_split_cadence as prior
        import seven_status

        assert str(Path(cadence_file_cache.__file__).resolve()) == release["file_cache"]["path"]
        cadence_file_cache.install()
        incumbent = prior.previous.previous.incumbent_module()
        existing = runpy.run_path(str(incumbent.ENTRY))
        baseline = existing["checked_release"]()
        existing["prior"]["active_sample"](existing["ops"], baseline | {"roster": release["roster"]})
        active230.install()
        earlier230.install(seven_status)
        latest230.install(seven_status)
        runpy.run_path(str(CYCLE), run_name="__main__")
    else:
        import diagnostic296_meter

        assert len(sys.argv) == 4 and sys.argv[1] == "--run-native-binding"
        install_meter(diagnostic296_meter, release)
        # The 296 wrapper changes only the active roster. Its cycle still
        # delegates the native binding to the epoch 230 release.
        previous = str(CONTROL / "epoch230_99633916_disk_cadence.py")
        sys.argv[0] = previous
        runpy.run_path(previous, run_name="__main__")


if __name__ == "__main__":
    main()
