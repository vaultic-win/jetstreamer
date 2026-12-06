"""Observe Foundation with the epoch 264 recorder retry roster and both existing epoch 266 accounting hooks."""

from pathlib import Path
import json
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
ENTRY = CONTROL / "epoch231_99919374_overlap_accounting_v2.py"
BOOKED = BASE / "horizon266-115063169-archive-restore-booked-link-v1/cadence.py"
RANGED = BASE / "horizon266-115063169-ranged-restore-link-v2/cadence.py"
BINDING = CONTROL / "epoch264_114058310_split_retry_cadence.py"
RELEASE = BASE / "horizon264-114058310-split-fleet-v2/acceptance.json"


def main():
    existing = runpy.run_path(str(ENTRY))
    ops = existing["ops"]
    ref, bound = ops["ref"], ops["bound"]
    assert ref(ENTRY)["sha256"] == "c049beb9b5cb316b3c6eeffcd31332e978c4cc157069948cb1ee27660cb0b3a9"
    assert ref(BOOKED)["sha256"] == "3927406d0aab000c6c9587c1869672db3298d18eae720e540505ccc9b3a4fc69"
    assert ref(RANGED)["sha256"] == "62018767d597b089a936fce28cf2e10ccb03ad858710e1a2de98316a6afe11f7"
    incumbent = existing["checked_release"]()
    release = bound(ref(RELEASE))
    assert release["cadence_entry"] == ref(Path(__file__))
    assert release["binding"] == ref(BINDING) and release["publication_authorized"] is False
    proof = bound(release["qualification"])
    assert proof["same_cutoff_equivalent"] and not proof["admission_issued"]
    roster = release["roster"]
    assert roster == proof["roster"] == ref(roster["path"])
    match sys.argv[1:]:
        case ["run"]:
            existing["prior"]["active_sample"](ops, incumbent | {"roster": roster})
            sys.argv[0] = str(BINDING)
            runpy.run_path(str(BINDING), run_name="__main__")
        case ["account"]:
            for path in (BOOKED, RANGED):
                accounting = runpy.run_path(str(path))
                _, qualification, _ = accounting["context"]()
                if evidence := accounting["measure"](ops, qualification, roster["path"]):
                    print(json.dumps(evidence), flush=True)
        case _:
            raise SystemExit("expected run or account")


if __name__ == "__main__":
    main()
