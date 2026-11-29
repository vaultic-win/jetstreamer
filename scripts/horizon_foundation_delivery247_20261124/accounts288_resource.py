"""Connect the selected epoch 288 shard holding invocation to Foundation's cadence."""

from pathlib import Path

from ordinary249.delivery248 import V, bound, props, ref


UNIT = "foundation-288-accounts-custody-v1.service"
ROOT = V / "horizon288-full-accounts-custody-preparation-v1"
RELEASE = V / "horizon288-accounts-custody-fleet-v1"
FIELDS = ["Id", "ActiveState", "SubState", "InvocationID", "MainPID", "NRestarts", "ControlGroup"]


def registration():
    selection = bound(ref(ROOT / "selected-inspection.json"))
    shard = selection["shard"]
    assert selection["schema"] == "foundation-epoch288-selected-shard-inspection-v1"
    assert type(shard) is int and 0 <= shard < 4
    runtime = ROOT / f"shard-{shard}-run"
    path = runtime / "park-launch.json"
    if not path.is_file():
        return None
    launch_ref = ref(path)
    launch = bound(launch_ref)
    admission = bound(launch["admission"])
    release = bound(ref(RELEASE / "acceptance.json"))
    assert launch["schema"] == "foundation-epoch288-shard-custody-launch-v1"
    assert launch["actual"]["Id"] == UNIT and launch["epoch"] == 288 and launch["shard"] == shard
    assert launch["admission"]["path"] == str(runtime / "admission.json")
    assert admission["unit"] == UNIT and admission["shard"] == shard
    assert launch["source"] == admission["source"] == selection["inspection"]
    assert launch["image"] == release["runner"]
    assert launch["retirement_authorized"] is False and launch["publication_authorized"] is False
    return launch_ref, launch, runtime


def configuration():
    registered = registration()
    if registered is None:
        return []
    _, launch, runtime = registered
    live = props(UNIT, FIELDS)
    if live["ActiveState"] in ("inactive", "failed"):
        assert live["MainPID"] == "0" and not live["ControlGroup"]
        return []
    assert (live["Id"], live["ActiveState"], live["SubState"], live["NRestarts"]) == (UNIT, "active", "running", "0")
    assert live["ControlGroup"] == "/system.slice/" + UNIT
    assert all(live[field] == launch["actual"][field] for field in ("InvocationID", "MainPID"))
    image = launch["image"]
    assert (Path("/proc") / live["MainPID"] / "exe").samefile(image["path"])
    return [dict(epoch=288, unit=UNIT, expected_invocation_id=live["InvocationID"],
                 main_pid=int(live["MainPID"]), scratch_path=str(runtime), executable=image["path"],
                 executable_sha256=image["sha256"])]


def retired_shards():
    paths = [ROOT / f"shard-{shard}-run/retirement-completion.json" for shard in range(4)]
    if not all(path.is_file() for path in paths):
        return []
    receipts = []
    for shard, path in enumerate(paths):
        completion_ref = ref(path)
        completion = bound(completion_ref)
        assert completion["schema"] == "foundation-epoch288-shard-retirement-completion-v1"
        assert (completion["epoch"], completion["shard"]) == (288, shard)
        assert completion["empty_root_retained"] and completion["requires_fresh_capacity_observation"]
        assert completion["verified_allocated_bytes_removed"] > 0
        assert completion["intent"]["path"] == str(path.with_name("retirement-intent.json"))
        plan = bound(bound(completion["intent"])["apply_plan"])
        custody = bound(plan["custody"])
        assert custody["schema"] == "foundation-epoch288-encrypted-shard-custody-v1"
        assert (custody["epoch"], custody["shard"]) == (288, shard)
        assert custody["remote_authenticated_decryption_verified"]
        assert custody["remote_ciphertext_sha256_verified"] and custody["restored_archive_reread_verified"]
        receipts.append(completion_ref)
    return receipts


def register(plan):
    registered = registration()
    if registered is None:
        return False
    reference, launch, _ = registered
    actual = launch["actual"]
    claim = dict(epoch=288, phase="private-holding", unit=UNIT, invocation_id=actual["InvocationID"],
                 expected_exec_start=actual["ExecStart"], evidence=[reference, launch["admission"]])
    claims = plan.setdefault("pipeline_claims", [])
    existing = [row for row in claims if row["unit"] == UNIT]
    assert not existing or existing == [claim]
    if not existing:
        claims.append(claim)
    gate = plan["gates"]["288"]
    if reference not in gate["evidence"]:
        gate["evidence"].append(reference)
    retired = retired_shards()
    if retired:
        gate["evidence"].extend(receipt for receipt in retired if receipt not in gate["evidence"])
        gate["next_action"] = (
            "Price a guarded epoch 288 restore and replay from the four verified private shards "
            "using a fresh capacity observation."
        )
    else:
        gate["next_action"] = "Accept this shard's authenticated readback and restore receipt before measuring retirement."
    return True


def owns(row):
    if row.get("unit", {}).get("Id") != UNIT:
        return False
    reference, launch, _ = registration()
    assert row["epoch"] == 288 and row["phase"] == "private-holding" and row["live"]
    assert row["expected_invocation_id"] == row["unit"]["InvocationID"] == launch["actual"]["InvocationID"]
    assert row["evidence"] == [reference, launch["admission"]]
    assert row["ordinary_replay_claim"] is False and row["current_sidecar_eta_valid"] is False
    return True
