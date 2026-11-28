"""Observe the guarded epoch 143 interval after Bank 61,794,627."""

from evidence import checked, need
from first_hourly143 import FirstHourlyProfile, EPOCH143, active, observe, recheck
import hourly143_status as first
import ram_retry143 as previous
import second_hourly143 as second


PROFILE = FirstHourlyProfile(
    143, bootstrap=61_794_627, terminal=61_801_662, tree_gib=60, producer_ram_gib=40,
    contract_sha="3fa9a2627b30442c69cec0c7741bc4bc9a7b57a02dee33927eec2832418b0d0e",
    node="/var/lib/jetstreamer/horizon_runtime_data/epoch143-third-hourly-20261128-v1/node-v1/jetstreamer-node",
    worker_sha=EPOCH143.worker_sha, interval="third", date="20261128",
)
PROFILE.contract["path"] = str(PROFILE.base / "contract-v2/LAUNCH_PROFILE.json")
ACTOR_FIELD = "private143_third_held"
PROGRESS_FIELD = "private143_third_first_progress"


def predecessor(contract, row):
    accepted = checked(contract["prefix_acceptance"])
    need(accepted["schema"] == "horizon-143-private-second-hourly-independent-acceptance-v1"
         and accepted["producer_invocation_id"] == "004593b7e31f4568b153befabbd4e0c9"
         and accepted["terminal_slot"] == PROFILE.bootstrap and not accepted["publication_authorized"]
         and not accepted["resource_credit_bytes"] and row and row["phase"] == "terminal"
         and row["actor"]["producer_invocation_id"] == accepted["producer_invocation_id"],
         "epoch 143 third interval lost its independently reread predecessor")
    return accepted


def census(context, parent):
    row = observe(context, PROFILE)
    if row is not None:
        contract = checked(PROFILE.contract)
        predecessor(contract, parent)
        recheck(parent, previous.PROFILE)
        actor = row["actor"]
        need(actor["closure"] == checked(actor["booking"])["closure"] == contract["prefix_acceptance"],
             "epoch 143 third interval changed its predecessor")
    return row


def baseline(previous_status):
    row = checked(previous_status) if previous_status else {}
    if ACTOR_FIELD not in row:
        return previous.baseline(previous_status)
    actor = checked(row[ACTOR_FIELD])
    contract = checked(PROFILE.contract)
    need(actor["contract"] == PROFILE.contract and actor["closure"] == contract["prefix_acceptance"]
         and actor["unit"] == PROFILE.unit and row["epoch"] == 143 and row["key"] == first.KEY
         and row["authenticated_readback"] and row["conditional_header"] == "If-Match",
         "different epoch 143 third-interval status chain")
    if row.get(PROGRESS_FIELD):
        progress = checked(row[PROGRESS_FIELD])
        need(progress["held_owner"] == row[ACTOR_FIELD]
             and progress["producer_invocation_id"] == actor["producer_invocation_id"],
             "epoch 143 third-interval status names another worker")
    return previous_status


def forecast(context, row, previous_status):
    if row["actor"]["contract"] != PROFILE.contract:
        return previous.forecast(context, row, previous_status)
    state = dict(previous_status, **{second.ACTOR_FIELD: previous_status.get(ACTOR_FIELD),
                                   second.PROGRESS_FIELD: previous_status.get(PROGRESS_FIELD)})
    report, detail = second.forecast(context, row, state, PROFILE)
    detail[ACTOR_FIELD] = detail.pop(second.ACTOR_FIELD)
    detail[PROGRESS_FIELD] = detail.pop(second.PROGRESS_FIELD)
    detail["estimate_model"] = "Private third-hourly replay and the retained canonical replay and delivery budget."
    need(bool(detail["producer_invocation_id"]) == active(row), "different 143 third-interval phase")
    return report, detail
