"""Refresh epoch 166 from its admitted bounded replay and native journal sample."""

import math

from evidence import need, utc
import after_72043593_runtime as route

FIRST = 72_043_594
TERMINAL = 72_050_466
EPOCH_END = 72_143_999


def measured(context, row, scope=(route.UNIT, FIRST, TERMINAL)):
    unit, first_slot, terminal = scope
    actor = row["actor"]
    records = [event for event in context.sample["diagnostic_replays"]
               if event["producer_unit"] == unit]
    if not records:
        return None
    event, = records
    observation = event.get("observation") or {}
    work = observation.get("useful_work")
    need(event["range"] == "166" and event["expected_producer_invocation_id"] == actor["invocation_id"],
         "different private 166 observer assignment")
    if not work or not work["sufficient_for_rates"]:
        return None
    first, last = work["first"], work["last"]
    append = work["append_log_evidence"]
    rate = work["slots_per_second"]
    need(event["status"] == "observed" and observation["invocation_binding_stable"]
         and work["journal_invocation_id"] == actor["invocation_id"]
         and append["stdout_append_binding_verified"] and append["producer_main_pid"] == actor["producer_pid"]
         and first_slot <= first["slot"] < last["slot"] <= terminal
         and first["terminal_slot"] == last["terminal_slot"] == terminal
         and last["realtime_microseconds"] <= int(context.now.timestamp()) * 1_000_000
         and work["slot_delta"] > 0 and work["transaction_delta"] > 0
         and math.isfinite(rate) and rate > 0,
         "different measured private 166 replay")
    return work


def owns(row, old):
    return row["grant"] is not None and (
        route.live(row) or row["phase"] == "drained" and old.get("current_guarded_admission") == row["grant"]
    )


def forecast(context, row, prior, old, *, scope=(route.UNIT, FIRST, TERMINAL)):
    actor = row["actor"]
    iid = actor["invocation_id"]
    same = old.get("producer_invocation_id") == iid and old.get("current_guarded_admission") == row["grant"]
    need(prior["epoch"] == 166 and prior["phase"] in ("replay", "verification")
         and (prior["phase"] != "replay" or same)
         and not row["resource_credit_bytes"], "different epoch 166 status owner")
    work = measured(context, row, scope)
    selection = row["phase"]
    age = round((context.now - utc(prior["sampled_at_utc"])).total_seconds() * 1000)
    need(age >= 0, "future epoch 166 status")
    planning = dict(old.get("estimate") or {})
    if work and planning.get("delivery_ms"):
        remaining = EPOCH_END - work["last"]["slot"]
        planning.update(latest_slot=work["last"]["slot"], slots_per_second=work["slots_per_second"],
                        replay_ms=math.ceil(1000 * remaining / min(2.0, work["slots_per_second"])),
                        checkpoint_handoff_ms=math.ceil(remaining / 6900) * 3600000)
        estimate = sum(planning[key] for key in ("replay_ms", "checkpoint_handoff_ms",
                                                "replay_recovery_allowance_ms", "delivery_ms"))
    else:
        estimate = prior["estimated_remaining_millis"] - age
    need(estimate > 0, "private epoch 166 estimate elapsed")
    phase = ("replay" if selection == "running" and (work or same and prior["phase"] == "replay")
             else "verification")
    report = dict(prior, phase=phase, sampled_at_utc=context.stamp,
                  elapsed_execution_millis=prior["elapsed_execution_millis"] + age,
                  estimated_remaining_millis=estimate)
    details = dict(producer_invocation_id=iid, current_guarded_admission=row["grant"],
                   current_guard=actor["first_guard"], private_transaction_progress=bool(work),
                   native_private_progress=work, measured_canonical_progress=False,
                   archive_sample=old.get("archive_sample"), estimate=planning,
                   estimate_model="Private epoch 166 replay and the retained checkpoint and delivery budget.")
    return report, details
