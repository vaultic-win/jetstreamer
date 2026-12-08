"""Bind the qualified epoch 231 mount layout to a static guard plan."""

import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import runpy
import subprocess


BASE = Path("/var/lib/jetstreamer")
KIT = Path(__file__).resolve().parent
NAMESPACE = BASE / "horizon231-99934488-retained-namespace-v1"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
GUARD = BASE / "horizon251-published-guard-20261118-v1/horizon251-standalone-guard"
GUARD_SHA = "938889f9dcca0b4bf271cf8c2cbad985edc3d841f944d132f1e96c8fad81386d"
ROOT = "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99934488-retained-v1"
UNIT = "horizon-qualify-checkpoint-continuation-231-99934488-retained-v1.service"
FIXTURE = "qa-foundation-231-99934488-retained-namespace-fixture-v1.service"


def main():
    assert os.geteuid() == 0 and __debug__
    with HELPER.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    ops = runpy.run_path(str(HELPER))
    ref, bound, seal, closed = (ops[key] for key in ("ref", "bound", "seal", "closed"))
    guard = ref(GUARD)
    assert guard["sha256"] == GUARD_SHA and not GUARD.stat().st_mode & 0o222
    with (KIT / "prepare.lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        completed = KIT / "static-guard-preparation.json"
        namespace_ref = ref(NAMESPACE / "completion.json")
        namespace = bound(namespace_ref)
        if completed.exists():
            assert bound(ref(completed))["namespace"] == namespace_ref
            return
        assert namespace["replay_admitted"] is namespace["publication_authorized"] is False
        assert namespace["schema"] == "foundation-epoch231-99934488-retained-namespace-completion-v1"
        layout = bound(namespace["layout"])
        fixture = namespace["fixture"]
        assert fixture["layout_sha256"] == namespace["layout"]["sha256"] and layout["run_root"] == ROOT
        assert fixture["images"] == layout["images"] and fixture["scratch_no_swap_bytes"] == 96 << 30
        assert fixture["replay_started"] is fixture["publication_authorized"] is False
        _, cursor = closed(FIXTURE, fixture["invocation_id"])
        assert cursor == namespace["pid1_success_cursor"]
        admission = bound(namespace["admission"])
        roster = bound(admission["fit"])
        assert roster["admission_issued"] is roster["publication_authorized"] is False
        minimum = roster["capacity"]["guard_floor_bytes"]
        assert minimum > 0
        cap = 8 << 30
        (KIT / "guard-receipts").mkdir(mode=0o700, exist_ok=True)
        plan_path = KIT / "static-guard-plan.json"
        plan = {
            "filesystem": "/", "invocation_id": "a" * 32, "maximum_root_physical_bytes": cap,
            "maximum_worker_vmas": 3_500_000, "minimum_free_bytes": minimum,
            "receipt_directory": str(KIT / "guard-receipts"),
            "schema": "jetstreamer-horizon-standalone-guard-plan-v1", "unit": UNIT, "worker_root": ROOT,
        }
        plan_ref = ref(plan_path) if plan_path.exists() else seal(plan_path, plan)
        assert bound(plan_ref) == plan
        validation = json.loads(subprocess.check_output([
            str(GUARD), str(plan_path), "--plan-sha256", plan_ref["sha256"], "--self-sha256", GUARD_SHA,
            "--validate-plan-only",
        ], text=True, timeout=20))
        assert validation["schema"] == "jetstreamer-horizon-standalone-static-plan-validation-v1"
        assert validation["unit"] == UNIT and validation["validated"] is True
        assert validation["plan_sha256"] == plan_ref["sha256"] and validation["self_sha256"] == GUARD_SHA
        assert validation["resource_samples_taken"] == 0
        assert all(validation[key] is False for key in (
            "protective_guard_proven", "producer_signaled", "replay_launch_authorized", "remote_mutations", "r2_mutations",
        ))
        validation_path = KIT / "static-guard-validation.json"
        validation_ref = ref(validation_path) if validation_path.exists() else seal(validation_path, validation)
        assert bound(validation_ref) == validation
        ready = seal(completed, {
            "schema": "foundation-epoch231-99934488-retained-static-guard-preparation-v1",
            "namespace": namespace_ref, "layout": namespace["layout"], "guard": guard,
            "guard_plan": plan_ref, "guard_validation": validation_ref, "capacity_floor_source": admission["fit"],
            "home_output_cap_bytes": cap, "scratch_no_swap_bytes": fixture["scratch_no_swap_bytes"],
            "profile_bound_to_invocation": False, "replay_admitted": False, "publication_authorized": False,
        })
        print(json.dumps(ready), flush=True)


if __name__ == "__main__":
    main()
