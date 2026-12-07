"""Bind the exact restored epoch 266 retry to the Foundation cadence."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon266-window-115107409-retained-fleet-v2/acceptance.json"
STATE = BASE / "horizon266-window-115063170-115107409-retained-runtime-v2"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115107409-retained-v2")
UNIT = "horizon-qualify-checkpoint-continuation-266-window-115107409-retained-v2.service"
VERSION = "window-115107409-retained-v2"
SCHEMA = "foundation-epoch266-window-115107409-retained-fleet-release-v2"
PREFLIGHT_SCHEMA = "foundation-epoch266-retained-115107409-retry-preflight-v1"
SOURCE = BASE / "horizon266-115107409-retained-overlap-source-v1/source-window.json"
SOURCE_SHA = "c96a33fa845bf26f24507b6eefbe7b2ef3415760c65f80459a64738c3347e12b"
CUSTODY = STATE / "restored-lineage/custody.json"
CYCLE = CONTROL / "cycle-epoch266-115107409-retry-v2.py"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    from epoch266_115107409_cadence import checked_release as previous_attempt
    import epoch296_128287189_direct_split_cadence as previous

    release = bound(sealed(RELEASE))
    assert release["schema"] == SCHEMA and release["fleet_reconcile_only"]
    assert release["admission_authorized"] is release["publication_authorized"] is False
    assert release["binding"] == sealed(Path(__file__).resolve())
    assert release["cycle"] == sealed(CYCLE)
    assert release["previous_release"] == sealed(previous.RELEASE)
    assert release["previous_cycle"] == sealed(previous.CYCLE)
    assert release["previous_binding"] == sealed(Path(previous.__file__).resolve())
    assert release["previous_fleet"] == previous.checked_release()["fleet"]
    assert release["profile"] == sealed(STATE / "profile.json")
    assert release["preflight"] == sealed(STATE / "preflight.json")
    assert release["restored_archive_custody"] == sealed(CUSTODY)
    assert release["source_window"] == sealed(SOURCE, SOURCE_SHA)
    assert release["launcher"] == sealed(RELEASE.parent / "epoch296_loader_focused_launch.py")
    assert release["terminal_chain"] == sealed(
        RELEASE.parent / "epoch266-window-115107409-retained-retry-terminal-chain.sh")
    preflight = bound(release["preflight"])
    assert preflight["schema"] == PREFLIGHT_SCHEMA and not preflight["worker_execution"]
    assert preflight["profile"] == release["profile"]
    assert preflight["restored_archive_custody"] == release["restored_archive_custody"]
    assert release["prestart_token_probe"] == preflight["prestart_token_probe"]
    profile = bound(release["profile"])
    assert profile["unit"] == UNIT and profile["run_root"] == str(ROOT)
    assert profile["node_plan_inputs"]["source_window"] == release["source_window"]
    assert profile["restored_archive_custody"] == release["restored_archive_custody"]
    previous = previous_attempt()
    for key in ("drain", "overlap", "strict_overlap", "source_window"):
        assert release[key] == previous[key], key
    timeout = STATE.with_name(STATE.name.removesuffix("v2") + "v1") / "runtime-timeout-guard-drained.json"
    assert release["original_timeout_drain"] == sealed(
        timeout, "5b3dfd2824268a356c045c3ec3c81ff68b105b2df4299d5f074ef680c0821596")
    assert profile["properties"]["RuntimeMaxSec"] == "32400"
    qualification = bound(release["qualification"])
    assert qualification["schema"] == "foundation-epoch266-115107409-retry-fleet-shadow-v1"
    assert qualification["same_cutoff_equivalent"]
    assert qualification["baseline_release"] == release["previous_release"]
    assert qualification["profile"] == release["profile"] and qualification["preflight"] == release["preflight"]
    assert qualification["restore_custody"] == release["restored_archive_custody"]
    assert qualification["admission_issued"] is qualification["publication_authorized"] is False
    for name in ("previous_fleet", "previous_cycle", "previous_binding", "fleet", "roster", "collector"):
        assert release[name] == qualification[name] == sealed(Path(release[name]["path"])), name
    return release


def install_meter(meter):
    release = checked_release()
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS and VERSION not in meter.WINDOWS_266
    meter.WINDOWS_266[VERSION] = (UNIT, ROOT, release["profile"]["sha256"], release["preflight"]["sha256"])
    meter.FOCUSED[VERSION] = (266, STATE.name, "epoch266-private-hourly-window")
    meter.ATTEMPTS += (VERSION,)


def render_cycle(raw, previous_sha):
    assert sha256(raw).hexdigest() == previous_sha
    source = raw.decode()
    meter = "successor296.install_meter(diagnostic296_meter)\n"
    marker = '    cohort += "-296direct-128287189"\n'
    previous_entry = ('str(T / "epoch296_128287189_direct_split_cadence.py"),\n'
                      '           "--run-native-binding"')
    block = """    retry266_release = retry266.checked_release()
    assert publication_handoff.checked_image(retry266_release["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retry266_release["fleet"]))
    if diagnostic296_meter.registration(retry266.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, retry266.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-266115107409retry"
"""
    for old, new in (
        (meter, meter + "import epoch266_115107409_retry_cadence as retry266\n"
         "retry266.install_meter(diagnostic296_meter)\n"),
        (marker, marker + block),
        (previous_entry, 'str(T / "epoch266_115107409_retry_cadence.py"),\n'
                         '           "--run-native-binding"'),
    ):
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def main():
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    import epoch296_128287189_direct_split_cadence as previous

    release = checked_release()
    if sys.argv[1:2] == ["--run-native-binding"]:
        assert len(sys.argv) == 4
        import diagnostic296_meter

        install_meter(diagnostic296_meter)
        sys.argv[0] = str(previous.__file__)
        runpy.run_path(str(previous.__file__), run_name="__main__")
        return

    incumbent = previous.previous.previous.incumbent_module()
    existing = runpy.run_path(str(incumbent.ENTRY))
    ops = existing["ops"]
    roster = release["roster"]
    if sys.argv[1:] == ["run"]:
        import epoch230_99556007_closed_status as earlier230
        import epoch230_99563895_closed_status as latest230
        import epoch230_99579782_retry_status_cadence as active230
        import seven_status

        baseline = existing["checked_release"]()
        existing["prior"]["active_sample"](ops, baseline | {"roster": roster})
        active230.install()
        earlier230.install(seven_status)
        latest230.install(seven_status)
        runpy.run_path(str(CYCLE), run_name="__main__")
    elif sys.argv[1:] == ["account"]:
        for path in (incumbent.BOOKED, incumbent.RANGED):
            accounting = runpy.run_path(str(path))
            _, qualification, _ = accounting["context"]()
            if evidence := accounting["measure"](ops, qualification, roster["path"]):
                print(json.dumps(evidence), flush=True)
    else:
        raise SystemExit("expected run, account or --run-native-binding")


if __name__ == "__main__":
    main()
