"""Observe one new invocation of the native unit and preserve its failed gate."""
from pathlib import Path

from evidence import bound, checked, need
import hourly170_from_73794079_status as history
import retry73794079_contract as contract
import retry73794079_native as gap

FIELD, UNIT, INTERFACE = history.FIELD, history.UNIT, contract.INTERFACE
FAILED_FIELD = "retained_private170_from_73794079_no_permit_terminal"
interface = contract.interface
active, project, status_fields = gap.active, history.project, history.status_fields


def retained_population(fleet, config):
    contract.original.stopped_owner(fleet)
    row = fleet.get(FIELD)
    if row and row["interface"] == INTERFACE:
        contract.require_failed(fleet[FAILED_FIELD])
        return gap.retained_population(fleet, config)
    contract.require_failed(row)
    return history.retained_population(fleet, config)


def history_config(fleet, config):
    row = retained_population(fleet, config)
    return dict(config, diagnostic_replays=[item for item in config["diagnostic_replays"]
                                            if item != row["observer_config"]])


def observe(context, row, observed_lane):
    if not gap.ACTOR.exists():
        contract.require_failed(row)
        need(not gap.RELEASE.exists() and not gap.ENROLLMENT.exists(),
             "retry evidence exists without an actor")
        return history.observe(context, row, observed_lane)
    if row["interface"] != INTERFACE:
        context.hourly170_retry_previous = contract.require_failed(row)
        row = None
    else:
        context.hourly170_retry_previous = contract.require_failed(context.fleet[FAILED_FIELD])
    return gap.observe(context, row, observed_lane)


def recheck(row):
    if row["interface"] == INTERFACE:
        gap.recheck(row)
    else:
        history.recheck(contract.require_failed(row))


def install(fleet, row, predecessor):
    if row["interface"] != INTERFACE:
        history.install(fleet, contract.require_failed(row))
        return
    fleet[FAILED_FIELD] = contract.require_failed(predecessor)
    gap.install(fleet, row)
    entry, = (record for record in fleet["epochs"] if record["epoch"] == 170)
    entry.update(current_private_diagnostic=row,
                 current_status_scope="Private epoch 170 interval 73,794,080–73,800,728 " + row["phase"] + ".")
    if active(row):
        entry.update(no_live_producer_claimed=False, current_repair_owner="/root",
                     state="executing" if row["phase"] == "worker" else "verification")


def legacy_fleet(fleet):
    """Project the old native terminal into earlier cutover validators."""
    row = fleet.get(FIELD)
    if not row or row["interface"] != INTERFACE:
        return fleet
    previous = contract.require_failed(fleet[FAILED_FIELD])
    return dict(fleet, **{FIELD: previous, "actual_active_private_diagnostics":
                [item for item in fleet["actual_active_private_diagnostics"] if item != row]})


def enroll(api, head, writer_ref):
    ready = checked(checked(writer_ref)["ready"])
    need(ready[contract.READY_KEY] == INTERFACE and ready["hourly170_from_73794079_interface"] == contract.original.INTERFACE
         and ready["hourly170_from_73794079_retry_drain"] == contract.FAILURE, "writer lacks the exact epoch 170 retry")
    fleet = checked(head)
    prior = fleet[FIELD]
    contract.require_failed(fleet[FAILED_FIELD] if prior["interface"] == INTERFACE else prior)
    scope = interface()
    actor_ref, actor = gap.read_actor()
    plan_ref = bound(Path(scope["plan_path"]))
    timer = gap.native.props(gap.GUARD_TIMER, ("Id", "ActiveState", "InvocationID"))
    need(timer["ActiveState"] == "active" and not Path(scope["barrier"]).exists() and not gap.RELEASE.exists(),
         "retry gate was already released or its timer is inactive")
    _, workers = gap.guard(scope, actor, None, dict(guard_plan=plan_ref, guard_timer_invocation_id=timer["InvocationID"]))
    need(not workers, "retry worker started before writer enrollment")
    if gap.ENROLLMENT.exists():
        ref = gap.enrollment(actor_ref, contract.checkpoint(scope))
        need(checked(ref)["writer_active"] == writer_ref, "retry belongs to another writer")
        return ref
    return gap.enroll(api, head, writer_ref)
