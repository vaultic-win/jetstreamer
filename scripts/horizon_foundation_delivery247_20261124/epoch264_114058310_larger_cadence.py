"""Register the larger epoch 264 replay in Foundation's standing observation."""

import json
from pathlib import Path
import runpy
import sys


BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = BASE / "horizon227-98201772-overlap-fleet-v1/acceptance.json"
PREVIOUS_SHA = "56e7fd65f464c38fd949abc5fd3c653a60fba4fa089f15cf90edf4adf42de080"
PREVIOUS_BINDING = CONTROL / "epoch264_114058310_split_retry_cadence.py"
RELEASE = BASE / "horizon264-114058310-split-fleet-v3/acceptance.json"
CYCLE = CONTROL / "cycle-epoch264-114058310-split-v3.py"
ENTRY = CONTROL / "epoch231_99919374_overlap_accounting_v2.py"
BOOKED = BASE / "horizon266-115063169-archive-restore-booked-link-v1/cadence.py"
RANGED = BASE / "horizon266-115063169-ranged-restore-link-v2/cadence.py"
VERSION = "epoch264-114058310-split-v3"
STATE = BASE / "horizon264-114058310-split-v3"
UNIT = "horizon-qualify-264-114058310-split-v3.service"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-264-114058310-split-v3")
KIND = "epoch264-private-114058310-split-window"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    previous_ref = sealed(PREVIOUS, PREVIOUS_SHA)
    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch264-114058310-split-fleet-release-v1"
    assert release["previous_release"] == previous_ref
    assert release["cadence_entry"] == sealed(Path(__file__)) and release["cycle"] == sealed(CYCLE)
    assert release["publication_authorized"] is False
    report = bound(release["qualification"])
    assert report["same_cutoff_equivalent"] and report["admission_issued"] is False
    assert report["baseline_release"] == previous_ref
    for name in ("fleet", "roster", "collector", "profile", "preflight", "build"):
        assert release[name] == report[name] == sealed(Path(release[name]["path"]))
    return release


def install_meter(meter):
    previous_paths = meter.attempt_paths
    previous_profile = meter.profile_path
    previous_registration = meter.registration
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS
    meter.FOCUSED[VERSION] = (264, STATE.name, KIND)
    meter.ATTEMPTS += (VERSION,)

    def attempt_paths(version):
        return (UNIT, STATE, ROOT) if version == VERSION else previous_paths(version)

    def profile_path(state, version):
        if version == VERSION:
            assert state == STATE
            return state / "profile.json"
        return previous_profile(state, version)

    def registration(version):
        row = previous_registration(version)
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
    text = raw.decode()
    meter = "split264_114058310_retry.install_meter(diagnostic296_meter)\n"
    mark = '    cohort += "-227strict-overlap-98201772"\n'
    native = 'str(T / "epoch264_114058310_split_retry_cadence.py"),\n           "--run-native-binding"'
    inject = """    larger_release = larger264.checked_release()
    fleet_image = Path(publication_handoff.checked_image(larger_release["fleet"]))
    if diagnostic296_meter.registration(larger264.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, larger264.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-264larger-scratch-114058310"
"""
    for before, after in (
        (meter, meter + "import epoch264_114058310_larger_cadence as larger264\n"
         "larger264.install_meter(diagnostic296_meter)\n"),
        (mark, mark + inject),
        (native, 'str(T / "epoch264_114058310_larger_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert text.count(before) == 1
        text = text.replace(before, after)
    compile(text, str(CYCLE), "exec")
    return text.encode()


def main():
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    release = checked_release()
    if sys.argv[1:2] == ["--run-native-binding"]:
        assert len(sys.argv) == 4
        import diagnostic296_meter

        install_meter(diagnostic296_meter)
        sys.argv[0] = str(PREVIOUS_BINDING)
        runpy.run_path(str(PREVIOUS_BINDING), run_name="__main__")
        return
    existing = runpy.run_path(str(ENTRY))
    ops = existing["ops"]
    ref = ops["ref"]
    assert ref(ENTRY)["sha256"] == "c049beb9b5cb316b3c6eeffcd31332e978c4cc157069948cb1ee27660cb0b3a9"
    assert ref(BOOKED)["sha256"] == "3927406d0aab000c6c9587c1869672db3298d18eae720e540505ccc9b3a4fc69"
    assert ref(RANGED)["sha256"] == "62018767d597b089a936fce28cf2e10ccb03ad858710e1a2de98316a6afe11f7"
    roster = release["roster"]
    if sys.argv[1:] == ["run"]:
        import epoch230_99556007_closed_status as earlier230
        import epoch230_99563895_closed_status as latest230
        import epoch230_99579782_retry_status_cadence as active230
        import seven_status

        incumbent = existing["checked_release"]()
        existing["prior"]["active_sample"](ops, incumbent | {"roster": roster})
        active230.install()
        earlier230.install(seven_status)
        latest230.install(seven_status)
        runpy.run_path(str(CYCLE), run_name="__main__")
    elif sys.argv[1:] == ["account"]:
        for path in (BOOKED, RANGED):
            accounting = runpy.run_path(str(path))
            _, qualification, _ = accounting["context"]()
            if evidence := accounting["measure"](ops, qualification, roster["path"]):
                print(json.dumps(evidence), flush=True)
    else:
        raise SystemExit("expected run, account or --run-native-binding")


if __name__ == "__main__":
    main()
