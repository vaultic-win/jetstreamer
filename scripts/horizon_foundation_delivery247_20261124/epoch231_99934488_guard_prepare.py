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
RUNTIME = BASE / "horizon231-99934488-retained-runtime-v1"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
GUARD = BASE / "horizon251-published-guard-20261118-v1/horizon251-standalone-guard"
GUARD_SHA = "938889f9dcca0b4bf271cf8c2cbad985edc3d841f944d132f1e96c8fad81386d"
ROOT = "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99934488-retained-v1"
UNIT = "horizon-qualify-checkpoint-continuation-231-99934488-retained-v1.service"
FIXTURE = "qa-foundation-231-99934488-retained-namespace-fixture-v2.service"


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
            prepared = ref(completed)
            assert bound(prepared)["namespace"] == namespace_ref
            emit_profile(prepared, namespace_ref, ops)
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
        RUNTIME.mkdir(mode=0o700, exist_ok=True)
        (RUNTIME / "guard-receipts").mkdir(mode=0o700, exist_ok=True)
        plan_path = KIT / "static-guard-plan.json"
        plan = {
            "filesystem": "/", "invocation_id": "a" * 32, "maximum_root_physical_bytes": cap,
            "maximum_worker_vmas": 3_500_000, "minimum_free_bytes": minimum,
            "receipt_directory": str(RUNTIME / "guard-receipts"),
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
        emit_profile(ready, namespace_ref, ops)


def emit_profile(prepared, namespace_ref, ops):
    ref, bound, seal = (ops[key] for key in ("ref", "bound", "seal"))
    guard = bound(prepared)
    assert guard["namespace"] == namespace_ref
    namespace = bound(namespace_ref)
    assert guard["layout"] == namespace["layout"]
    layout = bound(guard["layout"])
    prospect = bound(layout["prospect"])
    assert layout["run_root"] == prospect["run_root"] == ROOT
    assert namespace["fixture"]["images"] == layout["images"]
    assert guard["replay_admitted"] is guard["publication_authorized"] is False
    assert guard["profile_bound_to_invocation"] is False
    assert guard["home_output_cap_bytes"] == 8 << 30 and guard["scratch_no_swap_bytes"] == 96 << 30
    assert bound(guard["guard_plan"])["receipt_directory"] == str(RUNTIME / "guard-receipts")
    small = layout["small_inputs"]
    source = bound(small["source"])
    assert (source["epoch"], source["first_slot"], source["last_slot"], source["positions"]) == (
        231, 99_919_375, 99_934_488, 15_114)
    assert source["publication_authorized"] is source["replay_admitted"] is False
    snap = layout["snapshot"]["identity"]
    assert snap == prospect["snapshot"] and snap["path"] == layout["snapshot"]["target"]
    assert all(ref(image["path"]) == image for image in layout["images"].values())
    inputs = {
        "genesis": small["genesis"], "hourly_source": small["source"], "index_projection": small["projection"],
        "predecessor_terminal": small["bootstrap_terminal"],
        "predecessor_verification": small["bootstrap_verification"],
        "snapshot": {"path": snap["path"], "sha256": snap["sha256"]},
        "worker": layout["images"]["worker"],
    }
    profile = {
        "schema": "foundation-epoch231-adjacent-runtime-profile-v1",
        "epoch": 231, "first_slot": source["first_slot"], "last_slot": source["last_slot"],
        "unit": UNIT, "run_root": ROOT, "state_dir": str(RUNTIME),
        "node": layout["images"]["node"], "worker": layout["images"]["worker"], "guard": guard["guard"],
        "node_plan_inputs": inputs, "readonly_bindings": layout["indices"], "adjacent_layout": guard["layout"],
        "namespace": namespace_ref, "predecessor_verification": inputs["predecessor_verification"],
        "runtime_guard": prepared, "static_guard_plan": guard["guard_plan"],
        "guard_unit": "horizon-231-99934488-retained-protective-v1.service",
        "producer_cpus": "0-5", "guard_cpu": 7, "watcher_cpu": 9, "exclusive_cpus": "0-5,7,9,64-69,71,73",
        "properties": {"AllowedCPUs": "0-5", "MemoryMax": str(192 << 30), "MemorySwapMax": "0",
                       "RuntimeMaxSec": "32400"},
        "guard_ram_bytes": 1 << 30, "control_memory_bytes": 2 << 30,
        "guarded_whole_tree_cap_bytes": guard["home_output_cap_bytes"],
        "receipt_disk_bytes": 128 << 20, "scratch_tmpfs_bytes": guard["scratch_no_swap_bytes"],
        "publication_authorized": False,
    }
    profile_path = RUNTIME / "profile.json"
    profile_ref = ref(profile_path) if profile_path.exists() else seal(profile_path, profile)
    assert bound(profile_ref) == profile
    preflight = {
        "schema": "foundation-epoch231-99934488-retained-static-preflight-v1",
        "profile": profile_ref, "namespace": namespace_ref, "layout": guard["layout"],
        "guard_qualification": prepared, "epoch": 231, "first_slot": source["first_slot"],
        "last_slot": source["last_slot"], "worker_execution": False, "production_admission": False,
        "publication_authorized": False,
    }
    final = seal(RUNTIME / "preflight.json", preflight)
    print(json.dumps({"profile": profile_ref, "preflight": final}), flush=True)


if __name__ == "__main__":
    main()
