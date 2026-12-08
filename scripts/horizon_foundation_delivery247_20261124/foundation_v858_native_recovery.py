"""Resume the existing v858 observation with its qualified native fleet recovery."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = BASE / "horizon229-98977566-trace-fleet-v1/acceptance.json"
RELEASE = BASE / "horizon-foundation-v858-native-recovery-v1/acceptance.json"
CYCLE = CONTROL / "cycle-foundation-v858-native-recovery-v1.py"
SCHEMA = "foundation-v858-native-recovery-release-v1"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch229_98977566_trace_cadence as previous

    before = previous.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == SCHEMA
    assert release["previous_release"] == sealed(PREVIOUS)
    assert release["previous_binding"] == before["binding"] and release["previous_fleet"] == before["fleet"]
    assert release["binding"] == release["cadence_entry"] == sealed(Path(__file__).resolve())
    assert release["cycle"] == sealed(CYCLE)
    proof = bound(release["qualification"])
    assert proof["schema"] == "foundation-v858-native-recovery-qualification-v1"
    assert proof["same_cutoff_recovered"] and proof["admission_issued"] is proof["publication_authorized"] is False
    assert proof["observer"]["sha256"] == "8adb4e696f4bdd9cc812a0075ed027550b4ef5687447869ec63eb603ba9bef39"
    assert release["file_cache"] == before["file_cache"] == sealed(Path(before["file_cache"]["path"]))
    for key in ("fleet","roster","build_drain"):
        assert release[key] == proof[key] == sealed(Path(release[key]["path"])), key
    recovered = bound(proof["accepted_fleet"])
    assert recovered["observer_sha256"] == proof["observer"]["sha256"]
    assert (recovered["first_epoch"], recovered["last_epoch"]) == (201,300)
    assert release["admission_authorized"] is release["publication_authorized"] is False
    return release


def render_cycle(previous, raw):
    assert sha256(raw).hexdigest() == previous["cycle"]["sha256"]
    source = raw.decode()
    opening = "import epoch229_98977566_trace_cadence as trace229_binding\n"
    point = '    cohort += "-epoch229-98977566-trace"\n'
    native = 'str(T / "epoch229_98977566_trace_cadence.py"),\n           "--run-native-binding"'
    switch = '''    native_recovery = recovery858.checked_release()
    assert publication_handoff.checked_image(native_recovery["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(native_recovery["fleet"]))
'''
    # Keep the same cohort key for the already-saved plan. The new native
    # binary is selected after the old fleet binding and before reconciliation.
    for old, new in (
        (opening, opening + "import foundation_v858_native_recovery as recovery858\n"),
        (point, point + switch),
        (native, 'str(T / "foundation_v858_native_recovery.py"),\n           "--run-native-binding"'),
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

        incumbent = prior.previous.previous.incumbent_module()
        existing = runpy.run_path(str(incumbent.ENTRY))
        baseline = existing["checked_release"]()
        existing["prior"]["active_sample"](existing["ops"], baseline | {"roster":release["roster"]})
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
