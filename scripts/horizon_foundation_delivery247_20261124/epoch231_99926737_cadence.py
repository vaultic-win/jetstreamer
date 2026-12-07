"""Enroll the next retained epoch 231 replay in the active Foundation cadence."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import epoch296_128273877_direct_split_cadence as previous

BASE = previous.BASE
CONTROL = previous.CONTROL
RELEASE = BASE / "horizon231-99926737-retained-fleet-v1/acceptance.json"
CYCLE = CONTROL / "cycle-epoch231-99926737-retained-v1.py"
STATE = BASE / "horizon231-99926737-retained-runtime-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99926737-retained-v1")
UNIT = "horizon-qualify-checkpoint-continuation-231-99926737-retained-v1.service"
GUARD = "horizon-231-99926737-retained-protective-v1.service"
WATCHER = "epoch231-99926737-retained-terminal-v1.service"
VERSION = "retained-99926737-v1"
KIND = "epoch231-private-hourly-checkpoint"
SOURCE = BASE / "horizon231-99926737-retained-static-v1/retained-source.json"
SOURCE_SHA = "d83a6332d321e4ae1e5927b689e86637f7b5d2136e535ae0a812244a78184034"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    prior = previous.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch231-99926737-retained-fleet-release-v1"
    assert release["previous_release"] == sealed(previous.RELEASE)
    assert release["previous_fleet"] == prior["fleet"]
    assert release["binding"] == sealed(Path(__file__)) and release["cycle"] == sealed(CYCLE)
    assert release["launcher"] == sealed(RELEASE.parent / "epoch231_99811168_launch.py")
    assert release["source"] == sealed(SOURCE, SOURCE_SHA)
    source = bound(release["source"])
    assert release["profile"] == sealed(STATE / "profile.json")
    assert release["preflight"] == sealed(STATE / "preflight.json")
    assert release["prestart"] == sealed(STATE / "adjacent-prestart-qualification.json")
    preflight = bound(release["preflight"])
    assert preflight["profile"] == release["profile"] and preflight["adjacent_prestart"] == release["prestart"]
    assert preflight["prior_terminal"] == release["prior_terminal"] == source["prior_terminal"]
    assert preflight["strict_overlap"] == source["strict_overlap"]
    assert preflight["production_admission"] is preflight["publication_authorized"] is False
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
        assert admission["profile"] == release["profile"] and admission["preflight"] == release["preflight"]
        guard = meter.bound(launch["guard_release_fit"])
        assert guard["schema"] == "foundation-epoch231-hourly-guard-release-fit-v1"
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
    meter = "direct296.install_meter(diagnostic296_meter)\n"
    marker = '    cohort += "-296direct-128273877"\n'
    entry = 'str(T / "epoch296_128273877_direct_split_cadence.py"),\n           "--run-native-binding"'
    block = """    retained231_release = retained231.checked_release()
    assert publication_handoff.checked_image(retained231_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retained231_release["fleet"]))
    if diagnostic296_meter.registration(retained231.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retained231.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-231retained-99926737"
"""
    for old, new in (
        (meter, meter + "import epoch231_99926737_cadence as retained231\n"
         "retained231.install_meter(diagnostic296_meter)\n"),
        (marker, marker + block),
        (entry, 'str(T / "epoch231_99926737_cadence.py"),\n           "--run-native-binding"'),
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

    prior = previous.incumbent_module()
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
    else:
        raise SystemExit("expected run, account or --run-native-binding")


if __name__ == "__main__":
    main()
