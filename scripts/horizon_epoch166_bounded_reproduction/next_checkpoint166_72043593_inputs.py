"""Bind epoch 166 slots 72,043,594–72,050,466 after independent PoH verification."""

from following166_verify import after_72036831_prefix
from next166_enrollment import AFTER_72036831
from next166_terminal_event import verified_route
from next_checkpoint166_72029823_inputs import checked_binding, checked_proposal
from next_checkpoint166_inputs import runtime, save_bound_source

BOOT, END = 72_043_593, 72_050_466
UNIT = "horizon-qualify-166-from-72043593-20261203-v1.service"
STATE = runtime.RUNTIME / "epoch166-next-checkpoint-input-72043593-20261203-v1"
PREVIEW = dict(
    path="/home/sol/.jetstreamer-private/anza-epoch166-72050466-evidence-20261203/sealed/SUCCESSOR_PREVIEW.json",
    sha256="02b05738dbd548c13c1d0c214ac58fb4ba1013bb0ca954fe008f22be1cb9ee6a",
)
GENERATIONS = ("1634787353234207", "1634787354231372")


def binding():
    preview, objects = checked_proposal(PREVIEW, BOOT, END, GENERATIONS)
    return checked_binding(preview, objects, PREVIEW, after_72036831_prefix(independent=True),
                           AFTER_72036831.boot, BOOT, END)


def checked_source():
    pin, source = runtime.document(STATE / "SIGNED_SOURCE_PAIR.json")
    runtime.need(source == binding(), "different bound epoch 166 successor input")
    event = runtime.read(source["producer_terminal"])
    return pin, dict(event, invocation=event["pid1"]["INVOCATION_ID"]), source["bootstrap_object"]


def projection():
    from next166_capacity import price
    from next_checkpoint166_capacity import check_drained_predecessor

    def predecessor(fleet, roster, disk, terminal):
        return check_drained_predecessor(fleet, roster, disk, terminal, scope=verified_route(AFTER_72036831),
                                         field=AFTER_72036831.field, account_name=AFTER_72036831.account)

    return price(*checked_source(), boot=BOOT, end=END, unit=UNIT, check_predecessor=predecessor)


def bind():
    return save_bound_source(STATE, binding)
