"""Account for the epoch 227 strict comparison on the existing Foundation cadence."""

import json
from pathlib import Path
import runpy
import sys


BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = BASE / "horizon264-114058310-split-fleet-v2/acceptance.json"
PREVIOUS_SHA = "2126fff75feaf2ab6ba9ac57eb562ffc4f1180fb6cf6f4836e94bd0afd242040"
RELEASE = BASE / "horizon227-98201772-overlap-fleet-v1/acceptance.json"
CYCLE = CONTROL / "cycle-epoch227-98201772-overlap-v1.py"
ENTRY = CONTROL / "epoch231_99919374_overlap_accounting_v2.py"
BOOKED = BASE / "horizon266-115063169-archive-restore-booked-link-v1/cadence.py"
RANGED = BASE / "horizon266-115063169-ranged-restore-link-v2/cadence.py"


def checked_release():
    from epoch258_retry_cadence import sealed
    from ordinary249.delivery248 import bound

    previous_ref = sealed(PREVIOUS, PREVIOUS_SHA)
    release = bound(sealed(RELEASE))
    assert release["schema"] == "foundation-epoch227-98201772-overlap-fleet-release-v1"
    assert release["previous_release"] == previous_ref
    assert release["cadence_entry"] == sealed(Path(__file__)) and release["cycle"] == sealed(CYCLE)
    assert release["publication_authorized"] is False
    proof = bound(release["qualification"])
    assert proof["same_cutoff_equivalent"] and proof["admission_issued"] is False
    assert proof["baseline_release"] == previous_ref
    for name in ("fleet", "roster", "build"):
        assert release[name] == proof[name] == sealed(Path(release[name]["path"]))
    return release


def render_cycle(raw):
    source = raw.decode()
    origin = '    cohort += "-264recorder-retry-114058310"\n'
    injected = """    import epoch227_98201772_overlap_cadence as overlap227
    overlap_release = overlap227.checked_release()
    fleet_image = Path(publication_handoff.checked_image(overlap_release["fleet"]))
    cohort += "-227strict-overlap-98201772"
"""
    assert source.count(origin) == 1
    source = source.replace(origin, origin + injected)
    compile(source, str(CYCLE), "exec")
    return source.encode()


def main():
    sys.path.insert(0, str(BASE / "horizon249-delivery-v214-tools"))
    release = checked_release()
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
        raise SystemExit("expected run or account")


if __name__ == "__main__":
    main()
