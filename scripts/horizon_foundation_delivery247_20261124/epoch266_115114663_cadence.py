"""Select the qualified keeper-backed epoch 266 replay at the standing cadence."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon266-window-115114663-retained-fleet-v1/acceptance.json"
STATE = BASE / "horizon266-window-115063170-115114663-retained-runtime-v1"
ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115114663-retained-v1")
CYCLE = CONTROL / "cycle-epoch266-115114663-retained-v1.py"
SCHEMA = "foundation-epoch266-window-115114663-retained-fleet-release-v1"
PREVIOUS = BASE / "horizon-foundation-v856-native-recovery-v2/acceptance.json"
UNIT = f"horizon-qualify-{ROOT.name}.service"
VERSION = "window-115114663-retained"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound
    import foundation_v856_native_recovery_v2 as previous

    before = previous.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == SCHEMA and release["fleet_reconcile_only"]
    assert release["admission_authorized"] is release["publication_authorized"] is False
    assert release["binding"] == sealed(Path(__file__)) == release["cadence_entry"]
    assert release["cycle"] == sealed(CYCLE)
    assert release["file_cache"] == sealed(CONTROL / "cadence_file_cache.py")
    assert release["previous_release"] == sealed(PREVIOUS)
    assert release["previous_binding"] == before["binding"] and release["previous_fleet"] == before["fleet"]
    for label, path in (
        ("profile", STATE / "profile.json"),
        ("preflight", STATE / "preflight.json"),
        ("launcher", RELEASE.parent / "epoch296_loader_focused_launch.py"),
        ("terminal_chain", RELEASE.parent / "epoch266-window-115114663-retained-terminal-chain.sh"),
    ):
        assert release[label] == sealed(path), label
    profile = bound(release["profile"])
    preflight = bound(release["preflight"])
    assert profile["unit"] == UNIT and profile["run_root"] == str(ROOT)
    assert preflight["profile"] == release["profile"] and preflight["worker_execution"] is False
    assert release["keeper_projection"] == profile["keeper_projection"] == preflight["keeper_projection"]
    assert release["prestart_token_probe"] == preflight["prestart_token_probe"]
    source = bound(profile["node_plan_inputs"]["source_window"])
    assert release["strict_overlap"] == source["previous_strict_overlap"]
    proof = bound(release["qualification"])
    assert proof["same_cutoff_equivalent"] and proof["previous_release"] == release["previous_release"]
    assert proof["admission_issued"] is proof["publication_authorized"] is False
    for key in ("roster", "fleet", "profile", "preflight", "collector", "build_drain"):
        assert release[key] == proof[key] == sealed(Path(release[key]["path"])), key
    return release


def render_cycle(previous, raw):
    assert sha256(raw).hexdigest() == previous["cycle"]["sha256"]
    source = raw.decode()
    anchor = "    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n"
    existing = "import epoch227_98233224_retained_cadence as epoch227_retained\n"
    native = 'str(T / "foundation_v856_native_recovery_v2.py"),\n           "--run-native-binding"'
    inject = """    retained266 = epoch266_retained.checked_release()
    assert publication_handoff.checked_image(retained266["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(retained266["fleet"]))
    if diagnostic296_meter.registration(epoch266_retained.VERSION) is not None:
        diagnostic296_meter.register_attempt(plan, epoch266_retained.VERSION, ordinary_replay=False, include_focused=True)
    cohort += "-epoch266-115114663-retained"
"""
    for before, after in (
        (existing, existing + "import epoch266_115114663_cadence as epoch266_retained\n"
         "epoch266_retained.install_meter(diagnostic296_meter, epoch266_retained.checked_release())\n"),
        (anchor, inject + anchor),
        (native, 'str(T / "epoch266_115114663_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(before) == 1, before
        source = source.replace(before, after)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def install_meter(meter, release):
    assert VERSION not in meter.FOCUSED and VERSION not in meter.ATTEMPTS and VERSION not in meter.WINDOWS_266
    meter.WINDOWS_266[VERSION] = (UNIT, ROOT, release["profile"]["sha256"], release["preflight"]["sha256"])
    meter.FOCUSED[VERSION] = (266, STATE.name, "epoch266-private-hourly-window")
    meter.ATTEMPTS += (VERSION,)


def main():
    assert __debug__
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    release = checked_release()
    import cadence_file_cache

    assert Path(cadence_file_cache.__file__).resolve() == Path(release["file_cache"]["path"])
    cadence_file_cache.install()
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

        install_meter(diagnostic296_meter, release)
        prior = release["previous_binding"]["path"]
        sys.argv[0] = prior
        runpy.run_path(prior, run_name="__main__")


if __name__ == "__main__":
    main()
