"""Charge the private epoch 231 comparison before Foundation samples the fleet."""

import json
import os
from pathlib import Path
import runpy
import sys
import time

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
PREVIOUS = BASE / "horizon230-99610874-scratch-retry-fleet-v4/acceptance.json"
RELEASE = BASE / "horizon231-99919374-repair-overlap-roster-release-v1/acceptance.json"
OVERLAP = BASE / "horizon231-99919374-retained-repair-runtime-v1/strict-overlap-run-v1"
UNIT = "qa-foundation-231-99919374-repair-strict-overlap-v1.service"
SUPPORT = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
SUPPORT_SHA = "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"


def checked_release(ops):
    ref, bound = (ops[key] for key in ("ref", "bound"))
    release = bound(ref(RELEASE))
    previous = bound(release["previous_release"])
    assert release["schema"] == "foundation-epoch231-99919374-repair-overlap-roster-release-v1"
    assert release["previous_release"] == ref(PREVIOUS)
    binding = previous["binding"]
    assert binding["path"] == str(CONTROL / "epoch230_99610874_scratch_retry_v4_cadence.py")
    assert release["previous_binding"] == binding == ref(Path(binding["path"]))
    assert release["binding"] == ref(Path(__file__).resolve())
    checked = bound(release["qualification"])
    assert checked["same_cutoff_equivalent"] and not checked["admission_issued"]
    assert checked["roster"] == release["roster"] == ref(Path(release["roster"]["path"]))
    assert checked["scope"] == release["scope"] and checked["collector"] == previous["collector"]
    assert release["publication_authorized"] is False and checked["publication_authorized"] is False
    return release


def active_sample(ops, release):
    ref, bound, props, run, seal = (
        ops[key] for key in ("ref", "bound", "props", "run", "seal")
    )
    owner = props(UNIT, "Id,ActiveState,InvocationID,MainPID,ControlGroup,Job")
    if owner["ActiveState"] in ("inactive", "failed"):
        assert owner["MainPID"] == "0" and not owner["ControlGroup"] and not owner["Job"]
        return
    launch = ref(OVERLAP / "launch.json")
    registered = bound(launch)
    assert all(owner[key] == registered["owner"][key]
               for key in ("Id", "InvocationID", "MainPID", "ControlGroup"))
    destination = BASE / f"horizon262-foundation-roster-231-overlap-cadence-{time.time_ns()}"
    quote = json.loads(run(release["roster"]["path"], str(destination), "--active-census", timeout=75))
    assert quote == ref(destination / "roster.json")
    sampled = bound(quote)
    if sampled["active_verification_231_launch"] is None:
        drained = props(UNIT, "ActiveState,MainPID,ControlGroup,Job")
        assert drained["ActiveState"] in ("inactive", "failed")
        assert drained["MainPID"] == "0" and not drained["ControlGroup"] and not drained["Job"]
        return
    assert sampled["active_verification_231_launch"] == launch
    assert not sampled["admission_issued"]
    receipt = seal(destination / "overlap-cadence-receipt.json", {
        "schema": "foundation-epoch231-repair-overlap-cadence-accounting-v1",
        "census": quote, "launch": launch, "owner": owner,
        "publication_authorized": False,
    })
    print(json.dumps(receipt), flush=True)


if __name__ == "__main__":
    assert sys.argv[1:] == ["run"] and os.geteuid() == 0 and __debug__
    ops = runpy.run_path(str(SUPPORT))
    assert ops["ref"](SUPPORT)["sha256"] == SUPPORT_SHA
    release = checked_release(ops)
    active_sample(ops, release)
    sys.argv[0] = release["previous_binding"]["path"]
    runpy.run_path(sys.argv[0], run_name="__main__")
