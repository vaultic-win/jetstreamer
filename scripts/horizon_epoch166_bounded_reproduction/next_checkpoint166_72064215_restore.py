"""Restore the bound epoch 166 bootstrap for the interval through 72,070,826."""

import next_checkpoint166_72064215_inputs as inputs
from next166_capacity import price
from next166_enrollment import AFTER_72057246
from next166_terminal_event import verified_route
from next_checkpoint166_capacity import check_drained_predecessor

BOOT, END, STATE = inputs.BOOT, inputs.END, inputs.STATE
UNIT = "horizon-qualify-166-from-72064215-20261204-v1.service"
WORKER_CAP = 236 << 30


def checked_source():
    pin, source = inputs.runtime.document(STATE / "SIGNED_SOURCE_PAIR.json")
    inputs.runtime.need(source == inputs.binding(), "different bound source for epoch 166 through 72070826")
    event = inputs.runtime.read(source["producer_terminal"])
    return pin, dict(event, invocation=event["pid1"]["INVOCATION_ID"]), source["bootstrap_object"]


def projection():
    previous = AFTER_72057246

    def check_predecessor(fleet, roster, disk, terminal):
        return check_drained_predecessor(fleet, roster, disk, terminal, scope=verified_route(previous),
                                         field=previous.field, account_name=previous.account)

    return price(*checked_source(), boot=BOOT, end=END, unit=UNIT, check_predecessor=check_predecessor,
                 worker_cap=WORKER_CAP)
