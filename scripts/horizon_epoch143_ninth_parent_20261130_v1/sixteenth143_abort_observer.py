"""Retain the accepted pre-permit epoch 143 failure across reuse of its unit."""

from pathlib import Path
from types import SimpleNamespace

from evidence import bound, checked, need
from first_hourly143 import observe, process_ids, props


ABORT_INVOCATION = "f5c0fc1dc472466e90c9149882c78472"
ABORT = {
    "path": "/var/lib/jetstreamer/horizon_runtime_data/epoch143-sixteenth-hourly-20261202-v1/"
            f"held-abort-{ABORT_INVOCATION}/ARCHIVE.json",
    "sha256": "ee853e78b1eb6a5d0035106bc5777c1a142672fac01e3216b7cc3fe0796d44c1",
}
HISTORY = "sixteenth143_held_abort"


def accepted_abort(profile):
    archive = checked(ABORT)
    fleet = checked(archive["fleet"])
    row = fleet[profile.field]
    live_held = profile.base / "HELD_OWNER.json"
    archived_held, = (
        record for record in archive["files"] if record["original"] == str(live_held)
    )
    old_ref = row["held_owner"]
    archived_ref = dict(path=archived_held["path"], sha256=archived_held["sha256"])
    need(
        Path(ABORT["path"]).parent == profile.base / f"held-abort-{ABORT_INVOCATION}"
        and Path(archived_ref["path"]) == Path(ABORT["path"]).with_name(live_held.name)
        and old_ref == dict(path=str(live_held), sha256=archived_ref["sha256"])
        and archive["epoch"] == row["epoch"] == profile.epoch == 143
        and archive["invocation"] == row["actor"]["producer_invocation_id"] == ABORT_INVOCATION
        and archive["terminal"] == row["native_terminal"]
        and row["native_terminal"]["invocation_id"] == ABORT_INVOCATION
        and row["phase"] == "terminal" and row["unit"]["Id"] == row["actor"]["unit"] == profile.unit
        and row["actor"]["contract"] == profile.contract and checked(archived_ref) == row["actor"]
        and archive["retry_authorized"] is False
        and not row["canonical_replay_claimed"] and not row["transaction_replay_claimed"]
        and not row["archive_publication_authorized"] and not row["resource_credit_bytes"],
        "different retained sixteenth hold abort",
    )
    return row, archived_ref


def accepted_predecessor(row, failed, archived):
    need(
        row["phase"] == "terminal" and row["actor"] == failed["actor"]
        and row["held_owner"] in (failed["held_owner"], archived)
        and row["native_terminal"] == failed["native_terminal"]
        and row.get(HISTORY, ABORT) == ABORT,
        "sixteenth retry lost its accepted failed holder",
    )


def status_actor(ref, profile, progress):
    failed, archived = accepted_abort(profile)
    if ref in (failed["held_owner"], archived):
        need(not progress, "unreleased sixteenth hold has protected status evidence")
        return checked(archived)
    return checked(ref)


def observe_retry(context, profile):
    failed, archived = accepted_abort(profile)
    previous = context.fleet[profile.field]
    live_held = profile.base / "HELD_OWNER.json"
    live_ref = bound(live_held) if live_held.exists() else None
    if previous["actor"]["producer_invocation_id"] != ABORT_INVOCATION:
        need(previous.get(HISTORY) == ABORT, "sixteenth successor lost the archived failure")
        need(live_ref == previous["held_owner"], "sixteenth successor holder changed unexpectedly")
        return dict(observe(context, profile), **{HISTORY: ABORT})

    accepted_predecessor(previous, failed, archived)
    if live_ref is None or live_ref == failed["held_owner"]:
        manager = props(profile.unit)
        need(
            manager["Id"] == profile.unit and manager["InvocationID"] in ("", ABORT_INVOCATION)
            and manager["ActiveState"] in ("inactive", "failed")
            and manager["MainPID"] == manager["ControlPID"] == "0"
            and not manager["Job"] and not process_ids(profile),
            "sixteenth archived failure is not a drained vacancy",
        )
        return dict(failed, unit=manager, observer=context.sample_ref, held_owner=archived, **{HISTORY: ABORT})

    actor = checked(live_ref)
    need(actor["producer_invocation_id"] != ABORT_INVOCATION,
         "sixteenth successor reused the failed invocation")
    # A new holder must pass the normal first-observation booking check against
    # this exact fleet head. The previous holder remains bound by the archive.
    fleet = {key: row for key, row in context.fleet.items() if key != profile.field}
    next_context = SimpleNamespace(**(vars(context) | {"fleet": fleet}))
    return dict(observe(next_context, profile), **{HISTORY: ABORT})
