"""Preserve the incumbent Foundation owner accounting for the bounded 296 replay."""

from pathlib import Path
import runpy
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
ENTRY = CONTROL / "epoch231_99919374_overlap_accounting_v2.py"
BOOKED = BASE / "horizon266-115063169-archive-restore-booked-link-v1/cadence.py"
BINDING = CONTROL / "epoch296_128258593_retained_split_cadence.py"
RELEASE = BASE / "horizon296-128258593-retained-split-fleet-v1/acceptance.json"


def main():
    existing = runpy.run_path(str(ENTRY))
    ops = existing["ops"]
    ref, bound = ops["ref"], ops["bound"]
    assert ref(ENTRY)["sha256"] == "c049beb9b5cb316b3c6eeffcd31332e978c4cc157069948cb1ee27660cb0b3a9"
    assert ref(BOOKED)["sha256"] == "3927406d0aab000c6c9587c1869672db3298d18eae720e540505ccc9b3a4fc69"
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
            booked = runpy.run_path(str(BOOKED))
            _, booked_proof, _ = booked["context"]()
            if evidence := booked["measure"](ops, booked_proof, roster["path"]):
                print(evidence, flush=True)
        case _:
            raise SystemExit("expected run or account")


if __name__ == "__main__":
    main()
