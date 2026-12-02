"""Authenticate an unreleased signed-tail attempt before freeing its active pointer."""
import os
from pathlib import Path
import json
import subprocess

import signed_tail169_account as tail

FAILURE = "98e322203f7a4e70a38c781354912448"
HELD = tail.BASE / "HELD_OWNER.json"
GRANT = tail.BASE / "GRANT.json"
GUARDS = tail.BASE / "guard-receipts"
OUTPUT = tail.RUN / "ledger/epoch-169.signed-final-tail.jet"


def verify(checked, ref):
    attempt = Path(ref["path"]).parent
    tail.need(attempt.parent == tail.BASE and attempt.name.startswith("launch-attempt-")
              and Path(ref["path"]).name == "UNRELEASED_DRAIN.json", "foreign signed-tail drain path")
    closure = checked(ref)
    actor = checked(closure["actor"])
    intent = checked(actor["intent"])
    lease = checked(intent["lease"])
    plan = checked(actor["guard_plan"])
    refusal = checked(closure["refusal"])
    pid1 = checked(closure["manager"])
    iid = actor["producer_invocation_id"]
    tail.need(Path(closure["actor"]["path"]) == attempt / "DRAINED_HELD_OWNER.json"
              and Path(closure["refusal"]["path"]) == attempt / "REFUSAL.json"
              and Path(closure["manager"]["path"]) == attempt / "REFUSED_PID1.json"
              and Path(actor["intent"]["path"]) == attempt / "INTENT.json"
              and Path(intent["lease"]["path"]) == attempt / "LEASE.json"
              and Path(actor["guard_plan"]["path"]) == attempt / "GUARD_PLAN.json"
              and intent["barrier"] == str(attempt / "barrier") and closure["original_actor"] ==
              tail.pin(HELD, closure["actor"]["sha256"]), "unreleased receipts do not share one attempt")
    tail.need(iid == closure["invocation"] == refusal["invocation"] == plan["invocation_id"]
              and actor["producer_pid"] > 1 and iid != tail.OLD_IID
              and tail.UNIT == closure["producer"] == actor["producer_unit"] == intent["unit"] == lease["unit"] == plan["unit"]
              and actor["boot_id"] == refusal["boot_id"] == lease["boot_id"]
              and intent["interface"] == tail.INTERFACE and lease["donor"] == tail.DONOR
              and intent["enrollment"] == lease["enrollment"]
              and not intent["canonical_publication_authorized"] and not refusal["permit_present"]
              and not closure["worker_started"] and not closure["release_seen"]
              and not closure["publication_authorized"] and closure["resource_credit_bytes"] == 0,
              "unreleased signed-tail custody differs from its sealed producer")
    fleet = checked(closure["fleet"])
    tail.need(fleet["owner"] == "/root" and not any(
        row["unit"]["Id"] == tail.UNIT
        for row in fleet["actual_active_private_diagnostics"] + fleet["actual_executing_replays"]),
        "cannot clear the canonical pointer for an observed live signed tail")
    for path in (attempt / "barrier/allow", GRANT, OUTPUT, OUTPUT.with_suffix(".jet.segment.json"),
                 OUTPUT.with_suffix(".jet.sha256")):
        tail.need(not os.path.lexists(path), "signed-tail release or output exists: " + str(path))
    samples = closure["guard_samples"]
    sample_paths = {Path(pin["path"]) for pin in samples}
    sample_directory = attempt / "drained-guard-receipts"
    tail.need(samples and sample_paths == set(sample_directory.glob("sample-*.json"))
              and len(samples) == len(sample_paths) and all(p.parent == sample_directory for p in sample_paths),
              "incomplete archived signed-tail guard samples")
    first = actor["first_guard"]
    tail.need(plan["receipt_directory"] == str(GUARDS) and plan["worker_root"] == str(tail.RUN)
              and first["path"] == str(GUARDS / Path(first["path"]).name)
              and any(p["sha256"] == first["sha256"] and Path(p["path"]).name == Path(first["path"]).name
                      for p in samples), "signed-tail guard plan or first sample changed")
    exit_at = int(pid1["__REALTIME_TIMESTAMP"]) / 1_000_000
    for pin in samples:
        g = checked(pin)
        who = g["producer"]
        tail.need(g["guard_sha256"] == tail.GUARD_SHA and g["plan_sha256"] == actor["guard_plan"]["sha256"]
                  and g["plan"] == actor["guard_plan"]["path"] and g["producer_invocation_id"] == who["invocation_id"] == iid
                  and who["pid"] == actor["producer_pid"] and who["cgroup"] == tail.GROUP and who["restarts"] == 0
                  and g["producer_stop_enabled"] and not g["workers"] and not g["worker_observation_error"]
                  and not g["root_physical_observation_error"]
                  and g["recorded_unix_seconds"] <= exit_at and not g["remote_mutations"] and not g["r2_mutations"],
                  "archived guard does not prove a workerless signed-tail invocation")
    rows = subprocess.check_output(("/usr/bin/journalctl", "-q", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
        "_BOOT_ID=" + actor["boot_id"].replace("-", ""), "UNIT=" + tail.UNIT, "INVOCATION_ID=" + iid,
        "MESSAGE_ID=" + tail.SUCCESS, "MESSAGE_ID=" + FAILURE), text=True, timeout=15)
    tail.need(pid1["MESSAGE_ID"] in (tail.SUCCESS, FAILURE)
              and any(all(row.get(k) == v for k, v in pid1.items()) for row in map(json.loads, rows.splitlines())),
              "archive does not bind the actual PID 1 drain")
    if os.path.lexists(HELD):
        tail.need(checked(closure["original_actor"]) == actor, "another signed-tail actor owns the active pointer")
    for unit in (tail.UNIT, tail.GUARD_TIMER, tail.GUARD_SERVICE):
        tail.idle(unit)
    return closure
