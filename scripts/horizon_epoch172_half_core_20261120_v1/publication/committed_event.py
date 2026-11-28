"""Reconcile the original epoch 172 terminal and authenticated status for local verification."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import time

RT = Path("/var/lib/jetstreamer/horizon_runtime_data")
DELIVERY = RT / "epoch172-current-delivery-20261121-v1"
PACKAGE = DELIVERY / "event-tools-bounded"
sys.path.insert(0, str(PACKAGE))
import closure172
import retry10_event
import terminal_event as event

RECORD = DELIVERY / "COMMITTED_EVENT_FOR_VERIFICATION.json"
CONTROLLER = "horizon-archive-status-cadence-after172-20261120-v1.service"
FINALIZATION = {"path": str(DELIVERY / "ORIGINAL_ARCHIVE_FINALIZATION.json"),
                "sha256": "973e3314cf7666298920d750322675c6c0c0d42dbbf665a089681041ba97f845"}
need = event.need


def bound(ref, path, mode):
    need(ref["path"] == str(path), "foreign reference: " + str(path))
    data, seen = event.document(path, mode)
    need(seen == ref, "digest changed: " + str(path))
    return data


def clock(path, fleet):
    match = event.CYCLE.fullmatch(path.parent.name)
    need(path.parent.parent == RT and path.name == event.FLEET_NAME and match, "foreign fleet path")
    tag, day = match.groups()
    scheduled = dt.datetime.strptime(day + tag, "%Y%m%d%H%M%S").strftime("%Y-%m-%dT%H:%M:%SZ")
    sample = bound(fleet["observer"], RT / ("sample-" + path.parent.name + ".json"), 0o644)
    cadence = sample["cadence"]
    need(fleet["owner"] == "/root" and fleet["schema"] == "horizon-Root-complete-fleet-operational-review-v1"
         and sample["schema"] == "jetstreamer-horizon-live-resource-sample-v2"
         and cadence["observation_reason"] == "routine" and cadence["routine_minimum_interval_enforced"] is True
         and cadence["observed_interval_seconds"] >= cadence["minimum_interval_seconds"] == 1800
         and cadence["configured_not_before_utc"] == scheduled <= sample["recorded_at_utc"] <= sample["completed_at_utc"]
         and sample["recorded_at_utc"] == fleet["sampled_at_utc"], "unbound scheduled observer")
    return event.REPORTS / f"cycle{tag}-live166167170-19-{day}-v1"


def reports(fleet, folder):
    primary_ref = fleet["authenticated_status_audit"]
    full_ref = fleet["complete_active_status_audit"]
    primary = bound(primary_ref, folder / "COMPLETED.json", 0o600)
    full = bound(full_ref, folder / "COMPLETE_ACTIVE_STATUSES.json", 0o600)
    effective = primary["receipts"]
    current = full["receipts"]
    rows = {str(row["epoch"]): row for row in fleet["epochs"]}
    need(len(rows) == len(fleet["epochs"]) == 100 and set(map(int, rows)) == set(range(101, 201)),
         "incomplete assigned range")
    native = {str(epoch) for epoch in event.EPOCHS}
    retired = set(fleet.get("retained_publication_completions", {}))
    for key in retired:
        row = rows[key]
        need(row["state"] == "remote-ready" and row["inventory_state"] == "ready-pair"
             and not row.get("current_authenticated_status_receipt"), "unverified ready omission")
    registered = {key: row["current_authenticated_status_receipt"] for key, row in rows.items()
                  if row.get("current_authenticated_status_receipt")}
    need(fleet["all_active_status_reports_authenticated_readback"] is True
         and primary["schema"] == "horizon-status-full-range-audit-v1" and primary["owner"] == CONTROLLER
         and primary["primary_thread"] == fleet["primary_thread"]
         and primary["all_nineteen_existing_statuses_authenticated"] is True
         and primary["authenticated_status_count"] == len(native)
         and primary["status_epochs"] == sorted(event.EPOCHS)
         and primary["receipts"] == fleet["effective_status_receipts"]
         and set(effective) == native - retired
         and primary["archive_or_sidecar_mutations"] is False,
         "foreign compatibility report or unexplained status omission")
    need(full["schema"] == "horizon-all-current-authenticated-statuses-v1"
         and full["original_nineteen"] == primary_ref
         and full["observer"] == primary["observer"] == fleet["observer"]
         and full["sampled_at_utc"] == primary["sampled_at_utc"] == fleet["sampled_at_utc"]
         and full["fleet_predecessor"] == primary["fleet_predecessor"] == fleet["previous_Root_operational_review"]
         and full["authenticated_readback"] is primary["authenticated_readback"] is True
         and full["archives_or_sidecars_changed"] is False
         and full["authenticated_status_count"] == fleet["complete_active_status_count"] == len(current)
         and full["status_epochs"] == sorted(map(int, current))
         and current == fleet["complete_active_status_receipts"] == registered
         and all(current.get(key) == value for key, value in effective.items())
         and full["private140"] == current["140"] == fleet["current_private140_status_receipt"],
         "unbound complete status population")
    for key, ref in current.items():
        row = rows[key]
        # An independent status event can precede its adoption by a routine tick.
        # Only the closed 172 row is required to have been written by this tick.
        receipt = bound(ref, Path(ref["path"]), 0o600)
        need(receipt["epoch"] == int(key) and receipt["key"] == f"epoch-{key}.epoch-status.json"
             and receipt["authenticated_readback"] is True and row["status_publication"] == ref
             and row["current_status"] == receipt["after_status"]
             and row["current_coordinated_observer"] == fleet["observer"], "unbound epoch " + key)
    return primary, rows["172"]


def archive_binding(fleet, row, native, terminal, finalized):
    current = fleet["current_full172_finalization"]
    need(current == dict(native, phase="committed", identity=None, archive_result=FINALIZATION)
         and row["full172_local_commit"] == current["terminal"] == fleet["full172_local_commit"]
         and row["full172_guard_retirement"] == current["guard_retirement"] == fleet["full172_guard_retirement"]
         and row["full172_archive_finalization"] == FINALIZATION
         and terminal["epoch"] == finalized["epoch"] == 172
         and finalized["producer_invocation_id"] == current["producer_invocation_id"] == terminal["producer_invocation_id"]
         and finalized["live"] == current["live"] == terminal["live"]
         and terminal["source_admission"] == finalized["admission"] == native["admission"]
         and finalized["first_worker"] == native["first_worker"]
         and finalized["terminal_slot"] == 74735999 and finalized["slots"] == 432000,
         "different original replay, finalization or drain")
    archive = terminal["local_archive"]
    path = Path(archive["path"])
    origin = finalized["original_work_archive"]
    old_path = Path(origin["path"])
    meta = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1
         and not meta.st_mode & 0o222 and path != old_path
         and not os.path.lexists(old_path)
         and meta.st_dev == archive["device"] == origin["device"]
         and meta.st_ino == archive["inode"] == origin["inode"]
         and meta.st_size == archive["size"] == finalized["size"]
         and bool(re.fullmatch("[0-9a-f]{64}", archive["sha256"])),
         "different original or committed archive inode")
    sample = row["archive_sample"]
    legacy = dict(path=str(old_path), size=finalized["size"])
    need(sample == archive or sample == legacy, "status sample has no matching committed identity")
    return archive


def inspect(fleet_path, fleet_ref):
    fleet = bound(fleet_ref, fleet_path, 0o600)
    folder = clock(fleet_path, fleet)
    primary, entry = reports(fleet, folder)
    ref = primary["receipts"]["172"]
    row = bound(ref, folder / "epoch-172.receipt.json", 0o600)
    prev_ref = fleet["previous_Root_operational_review"]
    prev = bound(prev_ref, Path(prev_ref["path"]), 0o600)
    need(row["fleet_predecessor"] == prev_ref and prev["owner"] == "/root"
         and prev["effective_status_receipts"]["172"] == prev["complete_active_status_receipts"]["172"] == row["previous_receipt"]
         and primary["effective_status_predecessor"] == prev["authenticated_status_audit"]
         and entry["current_repair_owner"] == "/root" and entry["no_live_producer_claimed"] is True
         and entry["state"] == "verification" and row["sampled_at_utc"] == row["after_status"]["sampled_at_utc"] == fleet["sampled_at_utc"]
         and entry["full172_local_commit"] == fleet["full172_local_commit"]
         and entry["full172_guard_retirement"] == fleet["full172_guard_retirement"]
         and row["after_status"]["epoch"] == 172, "unbound verification predecessor or owner")
    for side in ("before", "after"):
        wire = (json.dumps(row[side + "_status"], sort_keys=True, separators=(",", ":")) + "\n").encode()
        need(row[side + "_etag"] == '"' + hashlib.md5(wire, usedforsecurity=False).hexdigest() + '"'
             and row[side + "_sha256"] == hashlib.sha256(wire).hexdigest(),
             "status body and authenticated " + side + " identity differ")
    native = closure172.inspect()
    terminal = bound(native["terminal"], DELIVERY / "TERMINAL_SUCCESS.json", 0o400)
    finalized = bound(FINALIZATION, DELIVERY / "ORIGINAL_ARCHIVE_FINALIZATION.json", 0o600)
    archive = archive_binding(fleet, row, native, terminal, finalized)
    profile = retry10_event.bounded_reader(172)
    accepted = retry10_event.status_evidence(fleet, primary, native["terminal"], row["archive_sample"], profile)
    need(accepted == ref, "epoch 172 conditionally published status changed")
    return dict(schema="horizon-172-committed-verification-event-v1", epoch=172, fleet=fleet_ref,
                sampled_at_utc=fleet["sampled_at_utc"], observer=fleet["observer"], compatibility_report=fleet["authenticated_status_audit"],
                complete_report=fleet["complete_active_status_audit"], authenticated_status=ref, etag=row["after_etag"],
                predecessor=row["previous_receipt"], terminal=native["terminal"], guard_retirement=native["guard_retirement"],
                original_finalization=FINALIZATION, committed_batch=terminal["committed_receipt"], sampled_archive=row["archive_sample"],
                committed_archive=archive, expectation=finalized["expected_boundary"], resource_credit_bytes=0,
                archive_verification_completed=False, archive_publication_authorized=False)


def current():
    now = time.time()
    candidates = []
    for folder in RT.glob("root??????-live166167170-????????-v1"):
        match = event.CYCLE.fullmatch(folder.name)
        path = folder / event.FLEET_NAME
        if match and path.exists():
            tag, day = match.groups()
            stamp = dt.datetime.strptime(day + tag, "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc).timestamp()
            if 0 <= now - stamp <= 2400:
                candidates.append((stamp, path))
    need(candidates, "no fresh complete fleet")
    path = max(candidates)[1]
    fleet, ref = event.document(path, 0o600)
    need(0 <= now - fleet["recorded_unix_seconds"] <= 2400 and retry10_event.head(ref) == ref,
         "fleet superseded or stale")
    return path, ref


def record():
    # Once the handoff exists it remains a dated publication event across later ticks.
    if RECORD.exists():
        old, ref = event.document(RECORD, 0o400)
        need(inspect(Path(old["fleet"]["path"]), old["fleet"]) == old, "different existing committed event")
        return ref
    path, ref = current()
    body = inspect(path, ref)
    need(current() == (path, ref), "cadence advanced before recording")
    try:
        event.once(RECORD, body)
    except FileExistsError:
        pass
    sealed, result = event.document(RECORD, 0o400)
    need(sealed == body, "concurrent event differs")
    return result


if __name__ == "__main__":
    need(os.geteuid() == 0 and sys.flags.isolated and __debug__, "run as isolated root")
    if sys.argv[1:] == ["check"]:
        result = inspect(*current())
    elif sys.argv[1:] == ["record"]:
        result = record()
    else:
        raise SystemExit("usage: committed_event.py check|record")
    print(json.dumps(result, sort_keys=True))
