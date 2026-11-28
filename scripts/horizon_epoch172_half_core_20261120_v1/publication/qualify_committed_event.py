"""Exercise the real cadence and original inode without submitting a publication."""
import copy
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import committed_event as eg


def qualify():
    path, fleet_ref = eg.current()
    fleet = eg.bound(fleet_ref, path, 0o600)
    folder = eg.clock(path, fleet)
    primary, entry = eg.reports(fleet, folder)
    status_ref = primary["receipts"]["172"]
    witness = eg.inspect(path, fleet_ref)
    row = eg.bound(status_ref, folder / "epoch-172.receipt.json", 0o600)
    native = eg.closure172.inspect()
    terminal = eg.bound(native["terminal"], eg.DELIVERY / "TERMINAL_SUCCESS.json", 0o400)
    source = eg.bound(eg.FINALIZATION, Path(eg.FINALIZATION["path"]), 0o600)
    results = []

    def refuses(label, fn):
        try:
            fn()
        except eg.event.Rejected:
            results.append(label)
        else:
            raise ValueError("accepted " + label)

    def substitute(item, field, value):
        original = eg.bound
        def read(ref, expected, mode):
            got = original(ref, expected, mode)
            if ref == item:
                got = dict(got, **{field: value})
            return got
        return patch.object(eg, "bound", side_effect=read)

    for label, ref, field, value in [
        ("foreign compatibility writer", fleet["authenticated_status_audit"], "owner", "/foreign"),
        ("foreign complete observer", fleet["complete_active_status_audit"], "observer", fleet["authenticated_status_audit"]),
        ("crossed complete report", fleet["complete_active_status_audit"], "original_nineteen", fleet_ref),
        ("hidden active epoch", fleet["complete_active_status_audit"], "receipts",
         {k: v for k, v in fleet["complete_active_status_receipts"].items() if k != "172"}),
        ("cross-epoch prior", status_ref, "previous_receipt", fleet["complete_active_status_receipts"]["140"]),
        ("different before ETag", status_ref, "before_etag", row["after_etag"]),
        ("different after ETag", status_ref, "after_etag", row["before_etag"]),
        ("crossed terminal", status_ref, "full172_local_commit", native["guard_retirement"]),
        ("crossed guard", status_ref, "full172_guard_retirement", native["terminal"]),
        ("changed finalization digest", status_ref, "full172_archive_finalization", dict(eg.FINALIZATION, sha256="0"*64)),
        ("crossed work path", status_ref, "archive_sample", dict(row["archive_sample"], path=eg.FINALIZATION["path"])),
        ("wrong source size", status_ref, "archive_sample", dict(row["archive_sample"], size=1)),
    ]:
        with substitute(ref, field, value):
            refuses(label, lambda: eg.inspect(path, fleet_ref))
    refs = fleet["complete_active_status_receipts"]
    refuses("stale fleet digest", lambda: eg.bound(dict(fleet_ref,sha256="0"*64), path, 0o600))
    refuses("wrong reference path", lambda: eg.bound(refs["172"], Path(refs["140"]["path"]), 0o600))
    omitted = copy.deepcopy(fleet)
    del omitted["retained_publication_completions"]["145"]
    refuses("unexplained missing status", lambda: eg.reports(omitted, folder))
    for slot in ("device", "inode"):
        changed = dict(source, original_work_archive=dict(source["original_work_archive"], **{slot: 1}))
        refuses("different physical " + slot, lambda: eg.archive_binding(fleet, row, native, terminal, changed))
    with patch.object(eg.os.path, "lexists", return_value=True):
        refuses("retained conflicting work alias", lambda: eg.archive_binding(fleet, row, native, terminal, source))
    modern = dict(row, archive_sample=terminal["local_archive"])
    assert eg.archive_binding(fleet, modern, native, terminal, source) == terminal["local_archive"]
    trial = HERE / "trial-record.json"
    with patch.object(eg, "RECORD", trial):
        first = eg.record()
        assert eg.record() == first and eg.bound(first,trial,0o400) == witness
    return dict(schema="horizon-172-committed-event-qualification-v1", fleet=fleet_ref, observer=witness["observer"],
                recovered_status=status_ref, before_etag=row["before_etag"], after_etag=row["after_etag"],
                original_finalization=eg.FINALIZATION, native_terminal=native["terminal"], guard=native["guard_retirement"],
                committed_archive=witness["committed_archive"], complete_report=witness["complete_report"],
                legacy_and_committed_samples_passed=True, repeat_record=first, refusals=results,
                source_sha256=eg.event.member(HERE/"committed_event.py",0o444)[1]["sha256"],
                fixture_sha256=eg.event.member(Path(__file__).resolve(),0o444)[1]["sha256"],
                production_services_started=[], canonical_writes=False)


if __name__ == "__main__":
    eg.need(os.geteuid() == 0 and sys.flags.isolated and __debug__, "isolated root fixture required")
    receipt = qualify()
    dest = HERE / "QUALIFIED.json"
    if not dest.exists():
        eg.event.once(dest, receipt)
    assert eg.event.document(dest,0o400)[0] == receipt
    print(json.dumps(eg.event.document(dest,0o400)[1]))
