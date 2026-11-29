"""Derive and seal only the epoch 162 interval-seven operator from its qualified predecessor."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from second_interval import bind, exact, need, reference, seal
from seventh162_scope import BASE, INTERFACE, INVOCATION, PAIR, PRIOR, SLOTS, UNIT, checked_inputs, relocation

PKG = BASE / "operator-54-v1"
PRIOR_PKG = PRIOR / "operator-54-v3"
FIELDS = ("current_private162_sixth_hourly", "current_private162_seventh_hourly")
SCOPE = dict(path=str(BASE / "SCOPE_54.json"),
             sha256="3f11f5d6a5e78899b669f525b4332ebd2eb32bd00538df0af1bbabe0466f9cf9")
STATIC = dict(path=str(BASE / "static-proof-v1/NATIVE_GUARD_VALIDATED.json"),
              sha256="ce0f412bbda221065dcf0edb47663c88f802f6751c7915150c527b636ed61bf8")


def adapt(name, text, prior, scope, proof):
    text = relocation(text).replace("162-sixth-replay-20261128-v1", "162-seventh-replay-20261129-v1")
    text = text.replace(PRIOR_PKG.name, PKG.name)
    if name == "layout.py":
        return exact(exact(text, prior["scope"]["sha256"], SCOPE["sha256"]),
                     prior["guard"]["sha256"], proof["guard"]["sha256"])
    if name == "terminal_bank.py":
        before = prior["terminal"]["terminal_witness"]
        after = scope["terminal"]["terminal_witness"]
        text = exact(exact(text, before["path"], after["path"]), before["sha256"], after["sha256"])
        return exact(text, "TARGET = 70025974", "TARGET = 70032960")
    if name == "close.py":
        text = exact(text, "(70019041,6934)", "(70025975,6986)")
        text = exact(exact(text, 'manifest["bootstrap"]["slot"] == 70019040',
                           'manifest["bootstrap"]["slot"] == 70025974'),
                     'manifest["terminal"]["slot"] == 70025974', 'manifest["terminal"]["slot"] == 70032960')
        return exact(text, "checkpoint slot=70025974 ", "checkpoint slot=70032960 ").replace("sixth ", "seventh ")
    if name == "status162.py":
        text = exact(text, f'FIELD = "{FIELDS[0]}"', f'FIELD = "{FIELDS[1]}"')
        text = exact(text, 'preceding = fleet.get("current_private162_fifth_third")',
                     f'preceding = fleet.get("{FIELDS[0]}")')
        text = exact(text, "d9549a048bdc4673947294053acf3826", INVOCATION)
        return exact(exact(text, "sixth162_provider.json", "seventh162_provider.json"),
                     "fifth 162 replay or custody changed", "sixth 162 replay or custody changed")
    if name == "launch.py":
        text = text.replace("sixth162_", "seventh162_")
        text = exact(text, "sixth_162_predecessor", "seventh_162_predecessor")
        return exact(exact(text, "sixth_162_accounting", "seventh_162_accounting"),
                     "different fifth interval custody", "different sixth interval custody")
    if name == "fifth162_gate_census.py":
        need(text.count("sixth162_price.py") == 2, "unexpected held-gate census source")
        return text.replace("sixth162_price.py", "seventh162_price.py")
    need(name == "held162_outcome.py", "unexpected predecessor operator member " + name)
    return text


def derive():
    checked_inputs()
    prior, scope, proof = (bind(pin) for pin in (INTERFACE, SCOPE, STATIC))
    pair = bind(PAIR)
    need(scope["previous_interface"] == INTERFACE and scope["previous"] == pair["predecessor_custody"]
         and scope["unit"] == UNIT and (scope["first_slot"], scope["last_slot"]) == (SLOTS[0] + 1, SLOTS[1])
         and scope["native_guard_validation"] == STATIC and scope["first_hourly_guard"] == proof["guard"],
         "different qualified seventh scope")
    package = bind(prior["provider"])
    need(package["destination"] == str(PRIOR_PKG), "different predecessor reader package")
    members = {}
    for row in package["members"]:
        name = row["name"]
        if not name.endswith(".py"):
            continue
        old = PRIOR_PKG / name
        need(old.parent == PRIOR_PKG and reference(old)["sha256"] == row["sha256"],
             "changed predecessor operator source")
        text = adapt(name, old.read_text(), prior, scope, proof)
        compile(text, name, "exec")
        members[name] = text.encode()
    need(set(members) == {"layout.py", "close.py", "status162.py", "terminal_bank.py",
                          "launch.py", "fifth162_gate_census.py", "held162_outcome.py"},
         "unexpected seventh operator source set")
    return prior, scope, proof, members


def merged_source():
    repo = HERE.parents[1]
    git = ["/usr/bin/git", "-c", "safe.directory=" + str(repo), "-C", str(repo)]
    paths = [str((HERE / name).relative_to(repo)) for name in (
        "seventh162_operator.py", "seventh162_scope.py", "second_interval.py", "third_inputs.py", "third_interval.py")]
    revision = subprocess.check_output([*git, "log", "-1", "--format=%H", "HEAD", "--", *paths],
                                       text=True).strip()
    subprocess.run([*git, "merge-base", "--is-ancestor", revision, "origin/account-updates"], check=True)
    for path in paths:
        need(subprocess.check_output([*git, "show", revision + ":" + path]) == (repo / path).read_bytes(),
             "operator source has not merged " + path)
    return revision


def prepare(prior, scope, proof, members):
    revision = merged_source()
    save = runpy.run_path(str(PRIOR_PKG / "layout.py"))["save"]
    stage = BASE / "operator-source-v1"
    stage.mkdir(mode=0o700, exist_ok=True)
    for name, body in members.items():
        save(stage / name, body)
    origin = stage / "ORIGIN.json"
    save(origin, dict(revision=revision, previous=prior["provider"], scope=SCOPE, verified_static=STATIC))
    names = sorted([*members, origin.name])
    deployed = seal({name: (stage / name, 0o444) for name in names}, PKG, save, plan_root=BASE)
    layout = runpy.run_path(str(PKG / "layout.py"))
    status = runpy.run_path(str(PKG / "status162.py"))
    terminal = runpy.run_path(str(PKG / "terminal_bank.py"))
    guard = bind(proof["cases"][0]["plan"])
    need(layout["scope"]() == scope and layout["sources"]() == scope["profile"]["readonly_projections"]
         and layout["profile"](36) == bind(scope["previous_lease"])["profile"]
         and layout["guard_plan"](guard["invocation_id"], guard["minimum_free_bytes"]) == guard
         and layout["UNIT"] == status["api"]().UNIT == terminal["UNIT"] == UNIT
         and status["FIELD"] == FIELDS[1] and terminal["TARGET"] == SLOTS[1]
         and terminal["WITNESS"] == Path(scope["terminal"]["terminal_witness"]["path"]),
         "different seventh producer, guard, observation or terminal route")
    return save(BASE / "INTERFACE_54.json", dict(
        operator_revision=revision, provider=deployed, scope=SCOPE, reader=reference(PKG / "status162.py"),
        unit=UNIT, field=FIELDS[1], first_slot=scope["first_slot"], last_slot=scope["last_slot"],
        previous=scope["previous"], previous_interface=INTERFACE, previous_held=scope["previous_held"],
        previous_grant=scope["previous_grant"], previous_lease=scope["previous_lease"],
        kernel_qualification=scope["kernel_qualification"], gate=proof["hold"], guard=proof["guard"],
        guard_validation=STATIC, bootstrap=scope["bootstrap"], terminal=scope["terminal"]), 0o400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("derive", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "run the seventh operator derivation as the operator")
    os.umask(0o077)
    derived = derive()
    if args.mode == "seal":
        result = prepare(*derived)
    else:
        result = {name: hashlib.sha256(body).hexdigest() for name, body in sorted(derived[-1].items())}
    print(json.dumps(result, sort_keys=True))
