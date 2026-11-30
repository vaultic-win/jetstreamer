"""Derive the twelfth epoch 162 replay operator from the sealed eleventh operator."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from eleventh162_operator import derive_members, prepare
from second_interval import bind, exact, need, reference
from twelfth162_scope import INTERFACE, SIZES, TWELFTH, qualify_inputs

BASE = TWELFTH.predecessor.with_name("epoch162-twelfth-replay-20261130-v1")
UNIT = "horizon-qualify-162-twelfth-replay-20261130-v1.service"
FIELD = "current_private162_twelfth_hourly"
EXTRA = ("twelfth162_operator.py", "twelfth162_scope.py", "twelfth162_inputs.py", "twelfth162_read.py",
         "eleventh162_terminal_operator.py", "eleventh162_bootstrap_operator.py",
         "qualify_twelfth162_native.py", "qualify_twelfth162_static.py")


def adapt(name, text, prior, scope, proof):
    text = text.replace("162-eleventh-replay", "162-twelfth-replay").replace("hold-162-eleventh", "hold-162-twelfth")
    if name == "layout.py":
        text = exact(text, prior["scope"]["sha256"], reference(BASE / "SCOPE_54.json")["sha256"])
        text = exact(text, prior["guard"]["sha256"], proof["guard"]["sha256"])
        previous_plan = bind(bind(prior["guard_validation"])["cases"][0]["plan"])
        plan = bind(proof["cases"][0]["plan"])
        return exact(text, f'MIN_FLOOR = {previous_plan["minimum_free_bytes"]}', f'MIN_FLOOR = {plan["minimum_free_bytes"]}')
    if name == "terminal_bank.py":
        old, new = (item["terminal"]["terminal_witness"] for item in (prior, scope))
        text = exact(exact(text, old["path"], new["path"]), old["sha256"], new["sha256"])
        return exact(text, f'TARGET = {TWELFTH.boot}', f'TARGET = {TWELFTH.last}')
    if name == "close.py":
        first, last = prior["first_slot"], prior["last_slot"]
        text = exact(text, f'({first},{last-first+1})', f'({last+1},{TWELFTH.last-last})')
        text = exact(text, f'manifest["bootstrap"]["slot"] == {first-1}', f'manifest["bootstrap"]["slot"] == {last}')
        text = exact(text, f'manifest["terminal"]["slot"] == {last}', f'manifest["terminal"]["slot"] == {TWELFTH.last}')
        return exact(text, f'checkpoint slot={last} ', f'checkpoint slot={TWELFTH.last} ').replace("eleventh ", "twelfth ")
    if name == "status162.py":
        text = exact(text, f'FIELD = "{prior["field"]}"', f'FIELD = "{FIELD}"')
        text = exact(text, 'preceding = fleet.get("current_private162_tenth_hourly")',
                     f'preceding = fleet.get("{prior["field"]}")')
        text = exact(text, bind(prior["previous_held"])["producer_invocation_id"], TWELFTH.invocation)
        text = exact(text, "eleventh162_provider.json", "twelfth162_provider.json")
        return exact(text, "tenth 162 replay or custody changed", "eleventh 162 replay or custody changed")
    if name == "launch.py":
        text = text.replace("eleventh162_", "twelfth162_")
        text = exact(text, "eleventh_162_predecessor", "twelfth_162_predecessor")
        text = exact(text, "eleventh_162_accounting", "twelfth_162_accounting")
        return exact(text, "different tenth interval custody", "different eleventh interval custody")
    if name == "fifth162_gate_census.py":
        need(text.count("eleventh162_price.py") == 2, "different held-gate source set")
        return text.replace("eleventh162_price.py", "twelfth162_price.py")
    need(name == "held162_outcome.py", "unexpected predecessor member " + name)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("derive", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "run as the operator with assertions enabled")
    os.umask(0o077)
    checked = qualify_inputs(TWELFTH, INTERFACE, SIZES)
    prior = bind(INTERFACE)
    prior_package = TWELFTH.predecessor / "operator-54-v1"
    scope = bind(reference(BASE / "SCOPE_54.json"))
    static = reference(BASE / "static-proof-v1/NATIVE_GUARD_VALIDATED.json")
    proof = bind(static)
    need(scope["previous_interface"] == INTERFACE and scope["previous"] == checked["pair"]["eleventh_closure"]
         and scope["unit"] == UNIT and (scope["first_slot"], scope["last_slot"]) == (TWELFTH.boot + 1, TWELFTH.last)
         and scope["native_guard_validation"] == static and scope["first_hourly_guard"] == proof["guard"],
         "different qualified twelfth scope")
    members = derive_members(prior_package, prior, scope, proof, adapt)
    if args.action == "derive":
        result = {name: hashlib.sha256(body).hexdigest() for name, body in sorted(members.items())}
    else:
        result = prepare(prior, scope, proof, members, base=BASE, prior_package=prior_package,
                         interface=INTERFACE, unit=UNIT, field=FIELD, last=TWELFTH.last, extra_paths=EXTRA)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
