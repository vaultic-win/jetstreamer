"""Bind epoch 166 slots 72,036,832–72,043,593 after independent PoH verification."""

from next_checkpoint166_72029823_inputs import checked_binding, checked_proposal
from next_checkpoint166_inputs import runtime, save_bound_source
from following166_verify import after_72029823_prefix
from next166_enrollment import AFTER_72029823
from next166_terminal_event import verified_route

BOOT, END = 72_036_831, 72_043_593
UNIT = "horizon-qualify-166-from-72036831-20261203-v1.service"
STATE = runtime.RUNTIME / "epoch166-next-checkpoint-input-72036831-20261203-v1"
PREVIEW = dict(
    path="/home/sol/.jetstreamer-private/anza-epoch166-72043593-evidence-20261203/sealed/SUCCESSOR_PREVIEW.json",
    sha256="f16a20d440985b97ca983d57cc5daa12831e83f78a9934aec3db7e9c72a63c8e",
)
GENERATIONS = ("1634787354460601", "1634787353234207")


def binding():
    preview, objects = checked_proposal(PREVIEW, BOOT, END, GENERATIONS)
    return checked_binding(preview, objects, PREVIEW, after_72029823_prefix(independent=True),
                           AFTER_72029823.boot, BOOT, END)


def checked_source():
    pin, source = runtime.document(STATE / "SIGNED_SOURCE_PAIR.json")
    runtime.need(source == binding(), "different bound epoch 166 successor input")
    event = runtime.read(source["producer_terminal"])
    return pin, dict(event, invocation=event["pid1"]["INVOCATION_ID"]), source["bootstrap_object"]


def projection():
    from next166_capacity import price
    from next_checkpoint166_capacity import check_drained_predecessor

    def predecessor(fleet, roster, disk, terminal):
        return check_drained_predecessor(fleet, roster, disk, terminal, scope=verified_route(AFTER_72029823),
                                         field=AFTER_72029823.field, account_name=AFTER_72029823.account)

    return price(*checked_source(), boot=BOOT, end=END, unit=UNIT, check_predecessor=predecessor)


def bind():
    return save_bound_source(STATE, binding)
