"""Bind and price epoch 166's continuation from the verified slot 72,016,542."""

from datetime import datetime
from pathlib import Path

import capture_enrollment_runtime as route
import next166_capacity as admission
from following_prepare import read, reference, save
from next166_terminal_event import FOLLOWING, checked_route, verified_route

BOOT = 72_016_542
END = 72_022_913
UNIT = "horizon-qualify-166-from-72016542-20261203-v1.service"
STATE = route.RUNTIME / "epoch166-next-checkpoint-input-20261203-v1"
PREVIOUS, PREVIOUS_UNIT, INVOCATION, _, _ = FOLLOWING
PREVIOUS_FIELD = "current_private166_from_72010490"
PREVIOUS_ACCOUNT = "epoch166_following_accounting"
PREVIEW = dict(path="/home/sol/.jetstreamer-private/anza-epoch166-next-preview-20261203-v1/FOLLOWING_SIGNED_INPUTS.json",
               sha256="48b0396d849d57cabd03590e4eead3a60932f8650279b22de24e9a417ef3be9a")


def proposal():
    preview = route.read(PREVIEW)
    prior = route.read(preview["prior_source"])
    boot, end = preview["bootstrap"], preview["terminal"]
    bootstrap, terminal = (read(point["metadata"]) for point in (boot, end))
    route.need(preview["schema"] == "horizon-166-following-checkpoint-preview-v1"
        and (preview["epoch"], preview["start"], preview["last"], preview["positions"]) == (166, BOOT + 1, END, END - BOOT)
        and not any(preview[key] for key in ("predecessor_closed_and_verified", "replay_admitted", "publication_authorized"))
        and preview["prior_source"]["path"] == str(PREVIOUS / "sealed/SIGNED_SOURCE_PAIR.json")
        and prior["last_slot"] == BOOT and prior["terminal_object"] == bootstrap
        and boot["bank_hash"] == prior["checkpoints"][-1]["bank_hash"]
        and boot["last_blockhash"] == prior["checkpoints"][-1]["last_blockhash"], "different signed predecessor")
    for point, obj, slot in ((boot, bootstrap, BOOT), (end, terminal, END)):
        vote = read(point["vote"])
        route.need(vote["slot"] == slot and vote["bank_hash"] == point["bank_hash"]
            and vote["last_blockhash"] == point["last_blockhash"] and vote["vote_signature"]
            and point["object"] == obj["storage_url"]
            and Path(obj["name"]).name.startswith(f"snapshot-{slot}-") and obj["size"] > 4096
            and reference(Path(point["prefix"]["path"])) == point["prefix"], "different signed checkpoint or generation")
    return preview, bootstrap, terminal


def binding():
    preview, bootstrap, terminal = proposal()
    adapter, grant, live, actor = checked_route(*FOLLOWING)
    prior_terminal = route.stable(PREVIOUS / "CHECKPOINT_TERMINAL.json")[0]
    event = route.read(prior_terminal)
    accepted = route.stable(PREVIOUS / "FULL_POH_ACCEPTED.json")[0]
    proof = route.read(accepted)
    plan = route.read(proof["admission"])
    owner = event["owner"]
    route.need(event["adapter"] == adapter and event["clean_exit"] and owner["phase"] == "drained"
        and owner["grant"] == grant and owner["actor"] == actor and live["identity"](owner) == live["identity"](live["observe"]())
        and event["pid1"]["INVOCATION_ID"] == actor["invocation_id"] == INVOCATION
        and proof["schema"] == "anza-166-independent-prefix-acceptance-v1"
        and proof["producer_terminal"] == plan["terminal"] == prior_terminal
        and proof["archive"] == plan["archive"] and plan["source_pair"] == preview["prior_source"]
        and proof["invocation"] == proof["pid1"]["INVOCATION_ID"] == plan["invocation"]
        and proof["pid1"]["MESSAGE_ID"] == route.SUCCESS
        and (proof["epoch"], proof["first_slot"], proof["last_slot"], proof["slots"], proof["mismatches"])
            == (166, 72_010_491, BOOT, BOOT - 72_010_490, 0)
        and not proof["complete_epoch"] and not proof["publication_authorized"], "different independently verified predecessor")
    return dict(schema="anza-166-following-input-bound-v1", epoch=166, first_slot=BOOT + 1, last_slot=END,
        positions=END - BOOT, signed_preview=PREVIEW, accepted_predecessor=accepted, producer_terminal=prior_terminal,
        bootstrap_object=bootstrap, terminal_object=terminal, checkpoints=[preview["bootstrap"], preview["terminal"]],
        predecessor_closed_and_verified=True, bootstrap_restored=False, replay_admitted=False, publication_authorized=False)


def bind():
    source = binding()
    STATE.mkdir(mode=0o700, exist_ok=True)
    return save(STATE / "SIGNED_SOURCE_PAIR.json", source)


def checked_source():
    pin = route.stable(STATE / "SIGNED_SOURCE_PAIR.json")[0]
    source = route.read(pin)
    route.need(source == binding(), "different bound epoch 166 successor input")
    event = route.read(source["producer_terminal"])
    return pin, dict(event, invocation=INVOCATION), source["bootstrap_object"]


def check_drained_predecessor(fleet, roster, disk, terminal, *, scope, field, account_name):
    _, unit, _, _, _ = scope
    _, _, live, _ = checked_route(*scope)
    recorded = terminal["owner"]
    sampled = fleet[field]
    account = roster[account_name]
    same = live["identity"](sampled) == live["identity"](recorded)
    if sampled["phase"] == "running":
        sampled_us = int(datetime.fromisoformat(fleet["sampled_at_utc"]).timestamp() * 1_000_000)
        same = (all(sampled[key] == recorded[key] for key in ("actor", "grant", "evidence"))
                and int(terminal["pid1"]["__REALTIME_TIMESTAMP"]) >= sampled_us)
    route.need(same and live["identity"](recorded) == live["identity"](account["owner"])
        and recorded["phase"] == "drained" and recorded["terminal"]["result"] == route.SUCCESS
        and recorded["terminal"]["status"] == "0" and account["charge"] == dict(home=0, ram=0, cpu=0)
        and disk["writes"].get(unit, 0) == 0
        and fleet["resource_credit_bytes"] == roster["resource_credit_bytes"] == 0
        and not any(actor["epoch"] == 166 for actor in roster["base_169"]["native"]["observed_actors"]),
        "the exact epoch 166 predecessor reservation has not drained")
    return fleet["authenticated_inventory"]


def checked_predecessor(fleet, roster, disk, terminal):
    return check_drained_predecessor(fleet, roster, disk, terminal, scope=FOLLOWING,
                                     field=PREVIOUS_FIELD, account_name=PREVIOUS_ACCOUNT)


def checked_verified_predecessor(fleet, roster, disk, terminal):
    return check_drained_predecessor(
        fleet, roster, disk, terminal, scope=verified_route(),
        field="current_private166_from_72016542", account_name="epoch166_next_checkpoint_accounting",
    )


def projection():
    return admission.price(*checked_source(), boot=BOOT, end=END, unit=UNIT, check_predecessor=checked_predecessor)
