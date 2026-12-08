"""Recover Foundation’s saved cutoff with the live epoch 212 guard booking."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = BASE / "horizon212-91635541-retained-fleet-v2/acceptance.json"
RELEASE = BASE / "horizon212-91635541-retained-fleet-v3/acceptance.json"
CYCLE = CONTROL / "cycle-epoch212-91635541-live-floor-v1.py"
SCHEMA = "foundation-epoch212-91635541-retained-fleet-release-v3"
PRESERVED = Path("/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v862")


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch212_91635541_retry_cadence as previous

    before = previous.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == SCHEMA
    assert release["previous_release"] == sealed(PREVIOUS)
    assert release["previous_binding"] == before["binding"] and release["previous_fleet"] == before["fleet"]
    assert release["previous_roster"] == before["roster"] and release["collector"] == before["collector"]
    assert release["binding"] == release["cadence_entry"] == sealed(Path(__file__).resolve())
    assert release["cycle"] == sealed(CYCLE)
    proof = bound(release["qualification"])
    assert proof["schema"] == "foundation-epoch212-91635541-live-floor-same-cutoff-v1"
    assert proof["previous_release"] == release["previous_release"] and proof["same_cutoff_equivalent"] is True
    assert proof["admission_issued"] is proof["publication_authorized"] is False
    assert proof["observer"]["sha256"] == "01604d9fb9d4b756bb8258ef87ad76a25cf5cf922ad52a26f1a14669c9ebceeb"
    assert release["file_cache"] == before["file_cache"] == sealed(Path(before["file_cache"]["path"]))
    for key in ("fleet","roster","build_drain"):
        assert release[key] == proof[key] == sealed(Path(release[key]["path"])), key
    recovered = bound(proof["recovered_fleet"])
    assert Path(proof["recovered_fleet"]["path"]).parent == PRESERVED
    assert recovered["observer_sha256"] == proof["observer"]["sha256"]
    assert recovered["plan"] == proof["plan"]["path"] and recovered["plan_sha256"] == proof["plan"]["sha256"]
    assert recovered["publication_authorized"] is recovered["producer_mutations"] is recovered["remote_mutations"] is False
    assert (recovered["first_epoch"], recovered["last_epoch"]) == (201,300)
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(previous, raw):
    assert sha256(raw).hexdigest() == previous["cycle"]["sha256"]
    source = raw.decode()
    opening = "import epoch212_91635541_retry_cadence as retry212_binding\n"
    point = '    cohort += "-epoch212-91635541-four-cpu-retry"\n'
    native = 'str(T / "epoch212_91635541_retry_cadence.py"),\n           "--run-native-binding"'
    switch = '''    repaired212 = floor212_binding.checked_release()
    assert publication_handoff.checked_image(repaired212["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(repaired212["fleet"]))
'''
    recover = "if len(sys.argv)==3 and sys.argv[1]=='recover-fleet':"
    finish = """if sys.argv[1:] == ["finish-v862-native"]:
    n = 862
    assert (root(n) / "completion.json").is_file()
    assert (root(n) / "fleet-acceptance.json").is_file()
"""
    # Keep the same cohort key for the already-saved plan. The new native
    # binary is selected after the old fleet binding and before reconciliation.
    for old, new in (
        (opening, opening + "import foundation_212_live_floor_cadence as floor212_binding\n"),
        (point, point + switch),
        (recover, finish + recover),
        (native, 'str(T / "foundation_212_live_floor_cadence.py"),\n           "--run-native-binding"'),
    ):
        assert source.count(old) == 1,old
        source = source.replace(old,new)
    compile(source,str(CYCLE),"exec")
    return source.encode()


def main():
    assert __debug__
    sys.path.insert(0,str(BASE/"horizon249-delivery-v214-tools"))
    release = checked_release()
    if sys.argv[1:] == ["run"]:
        import cadence_file_cache

        assert str(Path(cadence_file_cache.__file__).resolve()) == release["file_cache"]["path"]
        cadence_file_cache.install()
        import epoch230_99579782_retry_status_cadence as active230
        import epoch230_99556007_closed_status as earlier230
        import epoch230_99563895_closed_status as latest230
        import seven_status
        import epoch296_128287189_direct_split_cadence as prior

        if (PRESERVED / "native-status/completion.json").is_file():
            incumbent = prior.previous.previous.incumbent_module()
            existing = runpy.run_path(str(incumbent.ENTRY))
            baseline = existing["checked_release"]()
            existing["prior"]["active_sample"](existing["ops"], baseline | {"roster":release["roster"]})
        elif (PRESERVED / "completion.json").is_file():
            sys.argv[1:] = ["finish-v862-native"]
        # The saved v862 plan and reconciled fleet are already checked against
        # the exact preserved observer in checked_release(). Finish that cutoff
        # before requiring a fresh accepted fleet from the live roster.
        active230.install()
        earlier230.install(seven_status)
        latest230.install(seven_status)
        runpy.run_path(str(CYCLE),run_name="__main__")
    else:
        assert len(sys.argv)==4 and sys.argv[1]=="--run-native-binding"
        prior = release["previous_binding"]["path"]
        sys.argv[0] = prior
        runpy.run_path(prior,run_name="__main__")


if __name__=="__main__":
    main()
