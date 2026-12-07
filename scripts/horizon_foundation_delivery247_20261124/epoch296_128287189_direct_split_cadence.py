"""Enroll the Bank-bound epoch 296 successor in the Foundation cadence."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import epoch231_99926737_cadence as previous

BASE = previous.BASE
CONTROL = previous.CONTROL
RELEASE = BASE / "horizon296-128287189-direct-split-fleet-v1/acceptance.json"
CYCLE = CONTROL / "cycle-epoch296-128287189-direct-split-v1.py"
STATE = BASE / "horizon296-128287189-direct-split-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-296-direct-128287189-split-v1")
UNIT = "horizon-qualify-296-direct-128287189-split-v1.service"
VERSION = "epoch296-128287189-direct-split-v1"
KIND = "epoch296-private-direct-128287189-split-window"
SUBRANGE_ACCOUNT = BASE / "horizon266-115063169-subrange-restore-operator-v4/account.py"
SUBRANGE_ACCOUNT_SHA = "b97447c81dcbe66db843a1d7a9c1f9c07ca1a87f6e1e8d4d13b2b859b56ef2cc"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    prior = previous.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch296-128287189-direct-split-fleet-release-v1"
    assert release["previous_release"] == sealed(previous.RELEASE)
    assert release["previous_fleet"] == prior["fleet"]
    assert release["binding"] == sealed(Path(__file__)) and release["cycle"] == sealed(CYCLE)
    assert release["launcher"] == sealed(RELEASE.parent / "epoch296_128287189_direct_split_launch.py")
    assert release["source"] == sealed(STATE / "source.json")
    assert release["profile"] == sealed(STATE / "profile.json")
    assert release["preflight"] == sealed(STATE / "preflight.json")
    preflight = bound(release["preflight"])
    assert preflight["profile"] == release["profile"] and preflight["source"] == release["source"]
    assert preflight["worker_execution"] is preflight["publication_authorized"] is False
    terminal = bound(release["terminal_qualification"])
    assert terminal["binary"] == release["collector"] and terminal["tests_passed"] == release["terminal_tests"]
    assert terminal["absent_launch_refused"] and terminal["publication_authorized"] is False
    qualification = bound(release["qualification"])
    assert qualification["same_cutoff_equivalent"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    assert qualification["baseline_release"] == release["previous_release"]
    for name in ("fleet", "roster", "collector", "profile", "preflight", "build"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"]))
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
        assert guard["schema"] == "foundation-epoch296-128287189-direct-split-guard-release-fit-v1"
        assert guard["invocation_id"] == launch["invocation_id"]
        assert guard["roster"] == admission["roster"] and guard["guard_plan"] == launch["guard_plan"]
        assert guard["publication_authorized"] is False
        watcher = meter.bound(meter.sealed(STATE / "terminal-watcher.json"))
        assert watcher["registration"] == reference and watcher["artifact"] == release["collector"]
        assert watcher["publication_authorized"] is False
        return row

    meter.attempt_paths = attempt_paths
    meter.registration = registration


def render_cycle(raw, previous_sha):
    assert sha256(raw).hexdigest() == previous_sha
    source = raw.decode()
    meter = "retained231.install_meter(diagnostic296_meter)\n"
    marker = '    cohort += "-231retained-99926737"\n'
    entry = 'str(T / "epoch231_99926737_cadence.py"),\n           "--run-native-binding"'
    block = """    successor296_release = successor296.checked_release()
    assert publication_handoff.checked_image(successor296_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(successor296_release["fleet"]))
    if diagnostic296_meter.registration(successor296.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, successor296.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-296direct-128287189"
"""
    for old, new in (
        (meter, meter + "import epoch296_128287189_direct_split_cadence as successor296\n"
         "successor296.install_meter(diagnostic296_meter)\n"),
        (marker, marker + block),
        (entry, 'str(T / "epoch296_128287189_direct_split_cadence.py"),\n           "--run-native-binding"'),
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
        sys.argv[0] = str(previous.__file__)
        runpy.run_path(str(previous.__file__), run_name="__main__")
        return

    prior = previous.previous.incumbent_module()
    existing = runpy.run_path(str(prior.ENTRY))
    ops = existing["ops"]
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
        for path in (prior.BOOKED, prior.RANGED):
            accounting = runpy.run_path(str(path))
            _, qualification, _ = accounting["context"]()
            if evidence := accounting["measure"](ops, qualification, roster["path"]):
                print(json.dumps(evidence), flush=True)
        if ops["props"]("foundation-266-115063169-archive-restore-subrange-v4.service",
                        "ActiveState")["ActiveState"] == "active":
            assert sha256(SUBRANGE_ACCOUNT.read_bytes()).hexdigest() == SUBRANGE_ACCOUNT_SHA
            stages = runpy.run_path(str(SUBRANGE_ACCOUNT))
            if evidence := stages["measure"](ops, release["qualification"], roster["path"]):
                print(json.dumps(evidence), flush=True)
    else:
        raise SystemExit("expected run, account or --run-native-binding")


if __name__ == "__main__":
    main()
