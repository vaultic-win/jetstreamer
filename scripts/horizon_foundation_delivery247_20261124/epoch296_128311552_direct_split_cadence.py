"""Enroll the final private epoch 296 checkpoint in the standing observation."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

import epoch296_128301969_direct_split_cadence as previous

BASE = previous.BASE
CONTROL = previous.CONTROL
RELEASE = BASE / "horizon296-128311552-direct-split-fleet-v1/acceptance.json"
STATE = BASE / "horizon296-128311552-direct-split-v1"
CYCLE = CONTROL / "cycle-epoch296-128311552-direct-split-v1.py"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-296-direct-128311552-split-v1")
UNIT = "horizon-qualify-296-direct-128311552-split-v1.service"
VERSION = "epoch296-128311552-direct-split-v1"
KIND = "epoch296-private-direct-128311552-split-window"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    prior = previous.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch296-128311552-direct-split-fleet-release-v1"
    assert release["previous_release"] == sealed(previous.RELEASE)
    assert release["previous_fleet"] == prior["fleet"]
    assert release["previous_binding"] == prior["binding"]
    assert release["previous_cycle"] == prior["cycle"] == sealed(previous.CYCLE)
    assert release["binding"] == sealed(Path(__file__)) and release["cycle"] == sealed(CYCLE)
    assert CYCLE.read_bytes() == render_cycle(previous.CYCLE.read_bytes(), prior["cycle"]["sha256"])
    assert release["launcher"] == sealed(RELEASE.parent / "epoch296_128311552_direct_split_launch.py")
    assert release["profile"] == sealed(STATE / "profile.json")
    assert release["preflight"] == sealed(STATE / "preflight.json")
    profile = bound(release["profile"])
    preflight = bound(release["preflight"])
    assert preflight["profile"] == release["profile"]
    assert profile["source"] == preflight["source"] == release["source"]
    assert profile["canonical_selection"] == [128_301_970, 128_303_999]
    assert preflight["worker_execution"] is preflight["publication_authorized"] is False
    qualification = bound(release["qualification"])
    assert qualification["baseline_release"] == release["previous_release"]
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("fleet", "roster", "collector", "profile", "preflight", "build"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
    terminal = bound(release["terminal_qualification"])
    assert terminal["binary"] == release["collector"] and terminal["tests_passed"] == release["terminal_tests"]
    assert terminal["absent_launch_refused"] and terminal["publication_authorized"] is False
    assert release["publication_authorized"] is False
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
        reference, launch = row
        release = checked_release()
        assert launch["unit"] == UNIT and launch["profile"] == release["profile"]
        admission = meter.bound(launch["admission"])
        assert admission["profile"] == release["profile"] and admission["preflight"] == release["preflight"]
        guard = meter.bound(launch["guard_release_fit"])
        assert guard["schema"] == "foundation-epoch296-128311552-direct-split-guard-release-fit-v1"
        assert guard["invocation_id"] == launch["invocation_id"] and guard["guard_plan"] == launch["guard_plan"]
        assert guard["roster"] == admission["roster"] and guard["publication_authorized"] is False
        watcher = meter.bound(meter.sealed(STATE / "terminal-watcher.json"))
        assert watcher["registration"] == reference and watcher["artifact"] == release["collector"]
        assert watcher["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def render_cycle(raw, previous_sha):
    assert sha256(raw).hexdigest() == previous_sha
    source = raw.decode()
    meter = "next296.install_meter(diagnostic296_meter)\n"
    anchor = '    cohort += "-296direct-128301969"\n'
    entry = 'str(T / "epoch296_128301969_direct_split_cadence.py"),\n           "--run-native-binding"'
    old_eta = "if replay_status.is_file() and previous == ref(replay_status):"
    release = """    final296_release = final296.checked_release()
    assert publication_handoff.checked_image(final296_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(final296_release["fleet"]))
    if diagnostic296_meter.registration(final296.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, final296.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-296direct-128311552"
"""
    for old, new in (
        (meter, meter + "import epoch296_128311552_direct_split_cadence as final296\n"
         "final296.install_meter(diagnostic296_meter)\n"),
        (anchor, anchor + release),
        (entry, 'str(T / "epoch296_128311552_direct_split_cadence.py"),\n           "--run-native-binding"'),
        (old_eta, "if replay_status.is_file() and bound(previous) == bound(ref(replay_status)):"),
    ):
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def main():
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    release = checked_release()
    if sys.argv[1:2] == ["--run-native-binding"]:
        assert len(sys.argv) == 4
        import diagnostic296_meter

        install_meter(diagnostic296_meter)
        sys.argv[0] = previous.__file__
        runpy.run_path(previous.__file__, run_name="__main__")
        return

    assert sys.argv[1:] == ["run"]
    import epoch296_128287189_direct_split_cadence as prior
    import epoch230_99556007_closed_status as earlier230
    import epoch230_99563895_closed_status as latest230
    import epoch230_99579782_retry_status_cadence as active230
    import seven_status

    incumbent = prior.previous.previous.incumbent_module()
    existing = runpy.run_path(str(incumbent.ENTRY))
    baseline = existing["checked_release"]()
    existing["prior"]["active_sample"](existing["ops"], baseline | {"roster": release["roster"]})
    active230.install()
    earlier230.install(seven_status)
    latest230.install(seven_status)
    sys.argv[:] = [str(CYCLE), "run"]
    runpy.run_path(str(CYCLE), run_name="__main__")


if __name__ == "__main__":
    main()
