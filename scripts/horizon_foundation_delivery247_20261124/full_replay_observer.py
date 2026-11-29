"""Read and validate the registered Foundation cohort replays."""

import hashlib
import re
from pathlib import Path

from ordinary249.delivery248 import bound, props
from replay252 import sealed

FIELDS = ["ActiveState", "SubState", "InvocationID", "MainPID", "ControlGroup", "NRestarts"]


def registration_evidence(epoch, unit, root, registration, profile_path, profile_sha):
    source = sealed(registration)
    receipt = bound(source)
    iid = receipt["invocation_id"]
    assert receipt["schema"] == f"foundation-epoch{epoch}-replay-cadence-registration-v1"
    assert (receipt["epoch"], receipt["unit"], receipt["run_root"]) == (epoch, unit, str(root))
    assert re.fullmatch("[0-9a-f]{32}", iid) and receipt["ready"] is False
    profile_ref = sealed(profile_path, profile_sha)
    profile = bound(profile_ref)
    assert receipt["profile"] == profile_ref
    admission_ref = receipt["admission"]
    admission = bound(sealed(admission_ref["path"], admission_ref["sha256"]))
    assert admission["schema"] == f"foundation-epoch{epoch}-full-replay-admission-v1"
    assert admission["epoch"] == epoch and admission["publication_authorized"] is False
    assert admission["profile"] == profile_ref
    fit = bound(sealed(admission["roster"]["path"], admission["roster"]["sha256"]))
    assert fit["schema"] == f"foundation-epoch{epoch}-full-replay-roster-binding-v1"
    assert fit["full_replay_quote"]["inputs"] == profile["inputs"] and fit["capacity"]["fits"]
    handoff = bound(sealed(receipt["handoff"]["path"], receipt["handoff"]["sha256"]))
    assert handoff["producer"] == unit and handoff["invocation_id"] == iid and not handoff["ready"]
    guard_ref = receipt["active_guard"]
    guard = bound(sealed(guard_ref["path"], guard_ref["sha256"], native_receipt=True))
    guard_plan = bound(sealed(guard["plan"], guard["plan_sha256"]))
    assert guard["producer_invocation_id"] == guard["producer"]["invocation_id"] == iid
    assert guard["producer"]["cgroup"] == f"/system.slice/{unit}"
    assert guard["producer"]["pid"] == receipt["main_pid"] and guard["producer"]["restarts"] == 0
    assert guard["trip_reason"] is None and guard["producer_stop_enabled"] is True
    assert guard["guard_sha256"] == profile["guard"]["sha256"]
    assert (guard_plan["unit"], guard_plan["invocation_id"], guard_plan["worker_root"]) == (unit, iid, str(root))
    assert guard_plan["maximum_root_physical_bytes"] == profile["maximum_root_physical_bytes"]
    return receipt, profile, admission, fit, guard_plan, (source, profile_ref, admission_ref, guard_ref)


def configured_replay(epoch, unit, root, registration, get_evidence):
    if not registration.is_file():
        return []
    receipt, profile, inputs, _ = get_evidence()
    owner = props(unit, FIELDS)
    if (owner["ActiveState"], owner["SubState"]) != ("active", "running"):
        return []
    iid = receipt["invocation_id"]
    assert owner["InvocationID"] == iid and int(owner["MainPID"]) == receipt["main_pid"]
    assert owner["ControlGroup"] == f"/system.slice/{unit}" and owner["NRestarts"] == "0"
    proc = Path("/proc") / owner["MainPID"]
    assert (proc / "exe").samefile(inputs["replay_node"]["path"])
    assert (proc / "cmdline").read_bytes() == b"".join(arg.encode() + b"\0" for arg in profile["argv"])
    processes = Path("/sys/fs/cgroup") / owner["ControlGroup"].lstrip("/") / "cgroup.procs"
    scratch_paths = []
    for pid in processes.read_text().split():
        executable = Path("/proc") / pid / "exe"
        try:
            worker = executable.readlink()
        except FileNotFoundError:
            continue
        if worker.name == "historical-worker":
            assert worker.is_relative_to(root) and worker.resolve(strict=True) == worker
            with executable.open("rb") as stream:
                assert hashlib.file_digest(stream, "sha256").hexdigest() == inputs["worker"]["sha256"]
            scratch, = (path for path in worker.parents
                        if path.name == "scratch" and path.parent.parent.name == f"root-cohort-{epoch}-{epoch}")
            scratch_paths.append(scratch)
    if not scratch_paths:
        return []
    scratch, = scratch_paths
    assert props(unit, FIELDS) == owner
    return [dict(range=f"{epoch}-{epoch}", controller_unit=unit, producer_unit=unit,
                 expected_controller_invocation_id=iid, expected_producer_invocation_id=iid,
                 scratch_path=str(scratch), worker_executable_basename="historical-worker")]


def verify_replay_sample(unit, observed, configured):
    assert len(observed) == len(configured)
    for row, expected in zip(observed, configured, strict=True):
        assert row["range"] == expected["range"] and row["invocation_binding_stable"]
        assert row["scratch_path"] == expected["scratch_path"]
        for role in ("controller", "producer"):
            for end in ("before", "after"):
                identity = row[f"{role}_{end}"]
                assert identity["unit"] == unit and identity["restarts"] == 0
                assert identity["invocation_id"] == expected[f"expected_{role}_invocation_id"]


def replay_gate(epoch, unit, registration, get_evidence, plan, configured):
    if not registration.is_file():
        return
    _, _, _, sources = get_evidence()
    gate = plan["gates"][str(epoch)]
    for source in sources:
        if source not in gate["evidence"]:
            gate["evidence"].append(source)
    if unit not in plan["tracked_units"]:
        plan["tracked_units"].append(unit)
    if configured:
        gate.update(state="staged-admissible",
                    next_action=f"Track the guarded epoch {epoch} replay through its terminal checkpoint.")
