"""Resume the existing v856 observation with its qualified native fleet recovery."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = BASE / "horizon227-98233224-retained-observer-v3/acceptance.json"
RELEASE = BASE / "horizon-foundation-v856-native-recovery-v1/acceptance.json"
CYCLE = CONTROL / "cycle-foundation-v856-native-recovery-v1.py"
SCHEMA = "foundation-v856-native-recovery-release-v1"


def checked_release():
    from ordinary249.delivery248 import bound
    from epoch258_retry_cadence import sealed
    import epoch227_98233224_retained_cadence_v3 as previous

    before = previous.checked_release()
    release = bound(sealed(RELEASE))
    assert release["schema"] == SCHEMA
    assert release["previous_release"] == sealed(PREVIOUS)
    assert release["previous_binding"] == before["binding"] and release["previous_fleet"] == before["fleet"]
    assert release["binding"] == release["cadence_entry"] == sealed(Path(__file__).resolve())
    assert release["cycle"] == sealed(CYCLE)
    proof = bound(release["qualification"])
    assert proof["schema"] == "foundation-v856-native-recovery-qualification-v1"
    assert proof["same_cutoff_recovered"] and proof["admission_issued"] is proof["publication_authorized"] is False
    assert proof["observer"]["sha256"] == "dee1092c25c73bef9a3dd29118008070628576b3e91ff2505be06b92838b6c22"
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
    opening = "import epoch227_98233224_retained_cadence_v3 as retained227_observer\n"
    point = '    cohort += "-epoch227-98233224-retained"\n'
    native = 'str(T / "epoch227_98233224_retained_cadence_v3.py"),\n           "--run-native-binding"'
    switch = '''    native_recovery = recovery856.checked_release()
    assert publication_handoff.checked_image(native_recovery["previous_fleet"]) == str(fleet_image)
    fleet_image = Path(publication_handoff.checked_image(native_recovery["fleet"]))
'''
    # Keep the same cohort key for the already-saved plan. The new native
    # binary is selected after the old fleet binding and before reconciliation.
    for old, new in (
        (opening, opening + "import foundation_v856_native_recovery as recovery856\n"),
        (point, point + switch),
        (native, 'str(T / "foundation_v856_native_recovery.py"),\n           "--run-native-binding"'),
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
