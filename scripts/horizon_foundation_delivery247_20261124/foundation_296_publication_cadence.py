"""Enroll the drain-triggered epoch 296 publisher in the standing fleet."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

import foundation_296_v4_retry_cadence_v3 as previous

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon296-publication-native-release-v1/acceptance.json"
TOOLS = BASE / "horizon296-publication-dispatch-tools-v1"
CYCLE = CONTROL / "cycle-foundation-296-publication-v1.py"


def render_cycle(parent, raw, entry):
    assert sha256(raw).hexdigest() == parent["cycle"]["sha256"]
    source = raw.decode()
    for old, new in (
        ("import foundation_v856_native_recovery as recovery856\n",
         "import foundation_v856_native_recovery as recovery856\n"
         f"sys.path.insert(0, {str(TOOLS)!r})\nimport launch_publish_v4 as publication296\n"),
        ('    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n',
         '    publication296.register_fleet(plan, add)\n'
         '    if (publication296.STATE / "pipeline-claim.json").is_file():\n'
         '        cohort += publication296.reference(publication296.STATE / "pipeline-claim.json")["sha256"]\n'
         '    cohort = hashlib.sha256(cohort.encode()).hexdigest()\n'),
        ("    assert sorted(r['epoch'] for r in ordinary) == sorted(",
         "    ordinary = [r for r in ordinary if not publication296.owns_fleet(r, f)]\n"
         "    assert sorted(r['epoch'] for r in ordinary) == sorted("),
        (repr(str(CONTROL / "foundation_296_v4_retry_cadence_v3.py")) + ',\n           "--run-native-binding"',
         repr(str(entry)) + ',\n           "--run-native-binding"'),
    ):
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    _, parent = previous.checked_release()
    accepted = bound(sealed(RELEASE))
    entry = Path(__file__).resolve()
    assert accepted["schema"] == "foundation-epoch296-publication-native-release-v1"
    assert accepted["previous_release"] == sealed(previous.RELEASE)
    assert accepted["previous_binding"] == parent["cadence_entry"] and accepted["previous_roster"] == parent["roster"]
    assert accepted["binding"] == accepted["cadence_entry"] == sealed(entry)
    assert accepted["admission_authorized"] is accepted["publication_authorized"] is False
    for key in ("collector", "file_cache", "fleet"):
        assert accepted[key] == parent[key] == sealed(Path(parent[key]["path"])), key
    for key in ("roster", "build_drain", "cycle"):
        assert accepted[key] == sealed(Path(accepted[key]["path"])), key
    assert accepted["cycle"] == sealed(CYCLE)
    assert CYCLE.read_bytes() == render_cycle(parent, Path(parent["cycle"]["path"]).read_bytes(), entry)
    proof = bound(accepted["qualification"])
    assert proof["schema"] == "foundation-epoch296-publication-roster-qualification-v1"
    assert proof["previous_release"] == accepted["previous_release"] and proof["roster"] == accepted["roster"]
    assert proof["same_cutoff_equivalent"] is True
    assert proof["admission_issued"] is proof["publication_authorized"] is False
    for key, image in accepted["tools"].items():
        assert image == sealed(TOOLS / key)
    return accepted


def main():
    assert __debug__
    sys.path[:0] = [str(BASE / "horizon249-delivery-v214-tools"), str(TOOLS)]
    release = checked_release()
    if sys.argv[1:2] == ["--run-native-binding"]:
        assert len(sys.argv) == 4
        import epoch227_checkpoint_status
        import launch_publish_v4
        original = epoch227_checkpoint_status.owns
        try:
            epoch227_checkpoint_status.owns = lambda row, fleet: (
                original(row, fleet) or launch_publish_v4.owns_fleet(row, fleet)
            )
            previous.run_native_binding()
        finally:
            epoch227_checkpoint_status.owns = original
        return

    assert sys.argv[1:] == ["run"]
    import cadence_file_cache
    import epoch227_98241655_cadence as retained
    import epoch230_99579782_retry_status_cadence as active230
    import epoch230_99556007_closed_status as earlier230
    import epoch230_99563895_closed_status as latest230
    import epoch296_128287189_direct_split_cadence as prior
    import seven_status

    assert Path(cadence_file_cache.__file__).resolve() == Path(release["file_cache"]["path"])
    cadence_file_cache.install()
    incumbent = prior.previous.previous.incumbent_module()
    existing = runpy.run_path(str(incumbent.ENTRY))
    baseline = existing["checked_release"]()
    existing["prior"]["active_sample"](existing["ops"], baseline | {"roster": release["roster"]})
    active230.install()
    earlier230.install(seven_status)
    latest230.install(seven_status)
    previous.previous.normalize_replay_root(retained)
    runpy.run_path(release["cycle"]["path"], run_name="__main__")


if __name__ == "__main__":
    main()
