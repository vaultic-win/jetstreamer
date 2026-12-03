"""Retain the accepted pre-permit epoch 143 failure across reuse of its unit."""

from pathlib import Path
from types import SimpleNamespace

from evidence import bound, checked, need
from first_hourly143 import observe, process_ids, props


ABORT_INVOCATION = "bf66483366d841b4928dc04511bf0a50"
ABORT = {
    "path": "/var/lib/jetstreamer/horizon_runtime_data/"
            "epoch143-nineteenth-accepted-abort-20261203.9ugfds6i/ACCEPTED_ABORT.json",
    "sha256": "22a743ecdd45b2780ebc5f81b23ecc9d3354a0e966c2d90527527b26eda0c272",
}
HISTORY = "nineteenth143_held_abort"


def accepted_abort(profile):
    archive = checked(ABORT)
    custody = checked(archive["failure"])
    fleet = checked(archive["fleet"])
    row = fleet[profile.field]
    live_held = profile.base / "HELD_OWNER.json"
    archived = archive["archived_held"]
    preserved = custody["copies"]["HELD_OWNER.json"]
    need(
        archive["schema"] == "horizon-143-nineteenth-accepted-unreleased-abort-v1"
        and path_matches_custody(archived, preserved, live_held)
        and archive["original_held"] == row["held_owner"] == dict(path=str(live_held), sha256=archived["sha256"])
        and archive["epoch"] == row["epoch"] == profile.epoch == 143
        and archive["invocation"] == custody["invocation"] == row["actor"]["producer_invocation_id"] == ABORT_INVOCATION
        and archive["terminal"] == row["native_terminal"] and custody["terminal_cursor"] == row["native_terminal"]["cursor"]
        and row["native_terminal"]["invocation_id"] == ABORT_INVOCATION
        and row["phase"] == "terminal" and row["unit"]["Id"] == row["actor"]["unit"] == profile.unit
        and row["actor"]["contract"] == profile.contract and checked(archived) == row["actor"]
        and archive["retry_authorized"] is custody["gate_released"] is custody["replay_started"] is False
        and fleet["all_active_status_reports_authenticated_readback"] and row not in fleet["actual_active_private_diagnostics"]
        and not row.get("first_progress") and not row["canonical_replay_claimed"] and not row["transaction_replay_claimed"]
        and not row["archive_publication_authorized"] and not row["resource_credit_bytes"],
        "different retained nineteenth hold abort",
    )
    return row, archived


def path_matches_custody(archived, preserved, live_held):
    return (preserved["original"]["path"] == str(live_held)
            and archived["path"] == preserved["archived"]["path"]
            and archived["sha256"] == preserved["archived"]["sha256"] == preserved["original"]["sha256"])


def rebind_failure(fleet, profile):
    row = fleet.get(profile.field)
    if row and row["actor"]["producer_invocation_id"] == ABORT_INVOCATION:
        failed, archived = accepted_abort(profile)
        accepted_predecessor(row, failed, archived)
        return dict(fleet, **{profile.field: dict(row, held_owner=archived)})
    return fleet


def accepted_predecessor(row, failed, archived):
    need(
        row["phase"] == "terminal" and row["actor"] == failed["actor"]
        and row["held_owner"] in (failed["held_owner"], archived)
        and row["native_terminal"] == failed["native_terminal"]
        and row.get(HISTORY, ABORT) == ABORT,
        "nineteenth retry lost its accepted failed holder",
    )


def status_actor(ref, profile, progress):
    failed, archived = accepted_abort(profile)
    if ref in (failed["held_owner"], archived):
        need(not progress, "unreleased nineteenth hold has protected status evidence")
        return checked(archived)
    return checked(ref)


def observe_retry(context, profile):
    failed, archived = accepted_abort(profile)
    previous = context.fleet[profile.field]
    live_held = profile.base / "HELD_OWNER.json"
    live_ref = bound(live_held) if live_held.exists() else None
    if previous["actor"]["producer_invocation_id"] != ABORT_INVOCATION:
        need(previous.get(HISTORY) == ABORT, "nineteenth successor lost the archived failure")
        need(live_ref == previous["held_owner"], "nineteenth successor holder changed unexpectedly")
        return dict(observe(context, profile), **{HISTORY: ABORT})

    accepted_predecessor(previous, failed, archived)
    if live_ref is None or live_ref == failed["held_owner"]:
        manager = props(profile.unit)
        need(
            manager["Id"] == profile.unit and manager["InvocationID"] in ("", ABORT_INVOCATION)
            and manager["ActiveState"] in ("inactive", "failed")
            and manager["MainPID"] == manager["ControlPID"] == "0"
            and not manager["Job"] and not process_ids(profile),
            "nineteenth archived failure is not a drained vacancy",
        )
        return dict(failed, unit=manager, observer=context.sample_ref, held_owner=archived, **{HISTORY: ABORT})

    actor = checked(live_ref)
    need(actor["producer_invocation_id"] != ABORT_INVOCATION,
         "nineteenth successor reused the failed invocation")
    # A new holder must pass the normal first-observation booking check against
    # this exact fleet head. The previous holder remains bound by the archive.
    fleet = {key: row for key, row in context.fleet.items() if key != profile.field}
    next_context = SimpleNamespace(**(vars(context) | {"fleet": fleet}))
    return dict(observe(next_context, profile), **{HISTORY: ABORT})
