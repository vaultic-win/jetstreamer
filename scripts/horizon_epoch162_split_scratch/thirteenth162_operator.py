"""Derive the next checkpoint operator and check the derivation against the sealed twelfth one."""
import argparse
from functools import partial
import hashlib
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_operator import derive_members, prepare
from eleventh162_scope import qualify_inputs, replay_name
from second_interval import bind, exact, need, reference
from thirteenth162_scope import INTERFACE, SIZES, following_interval
from twelfth162_operator import EXTRA as PREVIOUS_SOURCES

EXTRA = (*PREVIOUS_SOURCES, "thirteenth162_operator.py", "thirteenth162_scope.py",
         "thirteenth162_inputs.py", "thirteenth162_read.py", "qualify_thirteenth162_native.py")


def replay_root(interval):
    return interval.predecessor.with_name(replay_name(interval.name))


def adapt(member, text, prior, scope, proof, *, interval, scope_pin, ancestor):
    previous, name = interval.previous, interval.name
    text = text.replace(interval.predecessor.name.removeprefix("epoch"), replay_name(name).removeprefix("epoch"))
    text = text.replace(f"162-{previous}-replay", f"162-{name}-replay")
    text = text.replace(f"hold-162-{previous}", f"hold-162-{name}")
    first, boot, last = prior["first_slot"], interval.boot, interval.last
    if member == "layout.py":
        text = exact(text, prior["scope"]["sha256"], scope_pin["sha256"])
        text = exact(text, prior["guard"]["sha256"], proof["guard"]["sha256"])
        old_plan = bind(bind(prior["guard_validation"])["cases"][0]["plan"])
        new_plan = bind(proof["cases"][0]["plan"])
        return exact(text, f'MIN_FLOOR = {old_plan["minimum_free_bytes"]}',
                     f'MIN_FLOOR = {new_plan["minimum_free_bytes"]}')
    if member == "terminal_bank.py":
        old, new = (item["terminal"]["terminal_witness"] for item in (prior, scope))
        text = exact(exact(text, old["path"], new["path"]), old["sha256"], new["sha256"])
        return exact(text, f"TARGET = {boot}", f"TARGET = {last}")
    if member == "close.py":
        text = exact(text, f"({first},{boot-first+1})", f"({boot+1},{last-boot})")
        text = exact(text, f'manifest["bootstrap"]["slot"] == {first-1}', f'manifest["bootstrap"]["slot"] == {boot}')
        text = exact(text, f'manifest["terminal"]["slot"] == {boot}', f'manifest["terminal"]["slot"] == {last}')
        text = exact(text, f"checkpoint slot={boot} ", f"checkpoint slot={last} ")
        return text.replace(previous + " ", name + " ")
    if member == "status162.py":
        text = exact(text, f'FIELD = "{prior["field"]}"', f'FIELD = "current_private162_{name}_hourly"')
        text = exact(text, f'preceding = fleet.get("current_private162_{ancestor}_hourly")',
                     f'preceding = fleet.get("{prior["field"]}")')
        text = exact(text, bind(prior["previous_held"])["producer_invocation_id"], interval.invocation)
        text = exact(text, f"{previous}162_provider.json", f"{name}162_provider.json")
        text = exact(text, f"{ancestor} 162 replay or custody changed", f"{previous} 162 replay or custody changed")
        if name == "fourteenth":
            helper = Path(__file__).with_name("checkpoint162_predecessor.py").read_text()
            text += "\n" + helper + "\n"
            text += (f"\ndef preceding_fleet(fleet):\n"
                     f"    return predecessor_fleet(fleet, {scope['previous_interface']!r}, {scope['previous']!r}, api())\n")
            text = exact(text, "def current(fleet):\n    l = api()", "def current(fleet):\n    fleet = preceding_fleet(fleet)\n    l = api()")
        elif name in ("fifteenth", "sixteenth", "seventeenth", "eighteenth", "nineteenth",
                      "twentieth", "twentyfirst", "twentysecond", "twentythird", "twentyfourth", "twentyfifth", "twentysixth",
                      "twentyseventh", "twentyeighth", "twentyninth", "thirtieth", "thirtyfirst", "thirtysecond", "thirtythird",
                      "thirtyfourth", "thirtyfifth", "thirtysixth", "thirtyseventh", "thirtyeighth"):
            before = f"return predecessor_fleet(fleet, {prior['previous_interface']!r}, {prior['previous']!r}, api())"
            after = f"return predecessor_fleet(fleet, {scope['previous_interface']!r}, {scope['previous']!r}, api())"
            text = exact(text, before, after)
        return text
    if member == "launch.py":
        text = text.replace(f"{previous}162_", f"{name}162_")
        text = exact(text, f"{previous}_162_predecessor", f"{name}_162_predecessor")
        text = exact(text, f"{previous}_162_accounting", f"{name}_162_accounting")
        return exact(text, f"different {ancestor} interval custody", f"different {previous} interval custody")
    if member == "fifth162_gate_census.py":
        price = f"{previous}162_price.py"
        need(text.count(price) == 2, "different held-gate source set")
        return text.replace(price, f"{name}162_price.py")
    need(member == "held162_outcome.py", "unexpected predecessor member " + member)
    return text


def predecessor_package(interval):
    live_predecessors = {"thirtythird": "thirtysecond", "thirtyfourth": "thirtythird", "thirtyfifth": "thirtyfourth",
                         "thirtysixth": "thirtyfifth", "thirtyseventh": "thirtysixth", "thirtyeighth": "thirtyseventh"}
    if interval.name in live_predecessors:
        need(interval.previous == live_predecessors[interval.name], "different live-inventory predecessor")
        return interval.predecessor / "operator-54-v2"
    return interval.predecessor / "operator-54-v1"


def derive(interval, interface, ancestor, pair):
    base = replay_root(interval)
    prior_package = predecessor_package(interval)
    prior = bind(interface)
    scope_pin = reference(base / "SCOPE_54.json")
    scope = bind(scope_pin)
    static = reference(base / "static-proof-v1/NATIVE_GUARD_VALIDATED.json")
    proof = bind(static)
    unit = f"horizon-qualify-{base.name.removeprefix('epoch')}.service"
    need(prior["field"] == f"current_private162_{interval.previous}_hourly"
         and bind(prior["previous_interface"])["field"] == f"current_private162_{ancestor}_hourly"
         and (prior["first_slot"], prior["last_slot"]) == (interval.previous_first, interval.boot)
         and scope["previous_interface"] == interface and scope["previous"] == pair[f"{interval.previous}_closure"]
         and scope["unit"] == unit and (scope["first_slot"], scope["last_slot"]) == (interval.boot + 1, interval.last)
         and scope["native_guard_validation"] == static and scope["first_hourly_guard"] == proof["guard"],
         "different checkpoint lineage, scope or native proof")
    adapter = partial(adapt, interval=interval, scope_pin=scope_pin, ancestor=ancestor)
    members = derive_members(prior_package, prior, scope, proof, adapter)
    return prior, scope, proof, members


def check_members(interval, interface, parent_interface, ancestor):
    deployed = bind(interface)
    pair = bind(reference(interval.packet / "CHECKPOINT_PAIR_METADATA.json"))
    *_, members = derive(interval, parent_interface, ancestor, pair)
    deployment = bind(deployed["provider"])
    sealed = {row["name"]: row["sha256"] for row in deployment["members"] if row["name"].endswith(".py")}
    package = Path(deployment["destination"])
    hashes = {name: hashlib.sha256(body).hexdigest() for name, body in members.items()}
    need(hashes == sealed and all(body == (package / name).read_bytes() for name, body in members.items()),
         "derived operators differ from the seven sealed " + interval.name + " sources")
    return hashes


def check_predecessor():
    from twelfth162_scope import INTERFACE as eleventh_interface, TWELFTH
    return check_members(TWELFTH, INTERFACE, eleventh_interface, "tenth")


def operator(interval, interface, sizes, ancestor, sources, action, *, generation=1):
    checked = qualify_inputs(interval, interface, sizes)
    prior, scope, proof, members = derive(interval, interface, ancestor, checked["pair"])
    if interval.name in ("thirtythird", "thirtyfourth", "thirtyfifth", "thirtysixth", "thirtyseventh", "thirtyeighth"):
        need(generation == 2 and predecessor_package(interval).name == "operator-54-v2",
             "the successor must preserve live inventory qualification")
    elif generation == 2:
        need(interval.name == "thirtysecond", "the live inventory operator is scoped to this checkpoint")
        from live_inventory162 import update_members
        members = update_members(members)
    if action == "seal":
        return prepare(prior, scope, proof, members, base=replay_root(interval),
                       prior_package=predecessor_package(interval), interface=interface,
                       unit=scope["unit"], field=f"current_private162_{interval.name}_hourly",
                       last=interval.last, extra_paths=sources, generation=generation)
    need(action == "derive", "unknown operator action")
    return {name: hashlib.sha256(body).hexdigest() for name, body in members.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check-predecessor", "derive", "seal"))
    action = parser.parse_args().action
    need(os.geteuid() == 0 and __debug__, "run as the checkpoint operator")
    os.umask(0o077)
    if action == "check-predecessor":
        result = check_predecessor()
    else:
        result = operator(following_interval(), INTERFACE, SIZES, "eleventh", EXTRA, action)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
