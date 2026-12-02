"""Price epoch 166's generation-pinned continuation after slot 72,010,490."""

import capture_enrollment_runtime as route
import next166_capacity as prior

BOOT = 72_010_490
END = 72_016_542
UNIT = "horizon-qualify-166-from-72010490-20261202-v1.service"
STATE = route.RUNTIME / "epoch166-following-input-20261202-v1"
INPUT = (route.RUNTIME / "epoch166-from-72004310-20261202-v1"
         / "verify-166-prefix-v1.UOXqOZ0e/FOLLOWING_INPUT_BOUND.json")
INPUT_SHA = "37dbcd8b968481161711f61e5466af1760e0a3eb9ae21f2fe338c00aea37e208"
PREVIOUS_UNIT = prior.NEXT_UNIT
PREVIOUS_FIELD = "current_private166_from_72004310"
PREVIOUS_ACCOUNT = "epoch166_successor_accounting"


def checked_source():
    pin, source = route.document(INPUT, INPUT_SHA)
    terminal = route.read(source["producer_terminal"])
    verified = route.read(source["accepted_predecessor"])
    preview = route.read(source["signed_preview"])
    boot, end = source["checkpoints"]
    bootstrap = source["bootstrap_object"]
    owner = terminal["owner"]
    route.need(
        source["schema"] == "anza-166-following-input-bound-v1" and source["epoch"] == 166
        and (source["first_slot"], source["last_slot"], source["positions"]) == (BOOT + 1, END, END - BOOT)
        and source["predecessor_closed_and_verified"]
        and not any(source[key] for key in ("bootstrap_restored", "replay_admitted", "publication_authorized"))
        and terminal["clean_exit"] and owner["phase"] == "drained"
        and owner["unit"]["Id"] == PREVIOUS_UNIT and owner["resource_credit_bytes"] == 0
        and terminal["pid1"]["INVOCATION_ID"] == owner["actor"]["invocation_id"]
        and verified["producer_terminal"] == source["producer_terminal"]
        and (verified["first_slot"], verified["last_slot"], verified["slots"], verified["mismatches"])
        == (prior.BOOT + 1, BOOT, BOOT - prior.BOOT, 0)
        and not verified["complete_epoch"] and not verified["publication_authorized"]
        and preview["bootstrap"] == boot and preview["terminal"] == end and preview["last"] == END
        and boot["slot"] == BOOT and bootstrap["generation"] == boot["generation"]
        and bootstrap["size"] > 0
        and bootstrap["storage_url"].endswith("/" + bootstrap["name"] + "#" + boot["generation"]),
        "different generation or verified predecessor for epoch 166",
    )
    return pin, dict(terminal, invocation=owner["actor"]["invocation_id"]), bootstrap


def checked_predecessor(fleet, roster, disk, terminal):
    recorded = terminal["owner"]
    latest = fleet[PREVIOUS_FIELD]
    account = roster[PREVIOUS_ACCOUNT]
    route.need(
        route.identity(recorded) == route.identity(latest) == route.identity(account["owner"])
        and latest["phase"] == "drained" and latest["terminal"]["result"] == route.SUCCESS
        and latest["terminal"]["status"] == "0"
        and account["charge"] == dict(home=0, ram=0, cpu=0)
        and disk["writes"].get(PREVIOUS_UNIT, 0) == 0
        and fleet["resource_credit_bytes"] == roster["resource_credit_bytes"] == 0
        and not any(row["epoch"] == 166 for row in roster["base_169"]["native"]["observed_actors"]),
        "epoch 166's previous producer or its already drained reservation changed",
    )
    return fleet["authenticated_inventory"]


def projection():
    return prior.price(*checked_source(), boot=BOOT, end=END, unit=UNIT,
                       check_predecessor=checked_predecessor)
