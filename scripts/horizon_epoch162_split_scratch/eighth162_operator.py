"""Derive and seal only the epoch 162 interval-eight operator from its qualified predecessor."""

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
from eighth162_scope import BASE, INTERFACE, INVOCATION, PAIR, PRIOR, SLOTS, UNIT, checked_inputs, relocation

PKG = BASE / "operator-54-v2"
PRIOR_PKG = PRIOR / "operator-54-v1"
FIELDS = ("current_private162_seventh_hourly", "current_private162_eighth_hourly")
SCOPE = dict(path=str(BASE / "SCOPE_54.json"),
             sha256="aa21e0db5f4cca9246c2a9c0743a1cc8ebc3a8c132c007d63ab8650308b15cd3")
STATIC = dict(path=str(BASE / "static-proof-v1/NATIVE_GUARD_VALIDATED.json"),
              sha256="ed6c2fd3ea5db96d3a40a033f908fcce02a165d1ba6ed42bbe63b78d3a1546b4")


def adapt(name, text, prior, scope, proof):
    text = relocation(text).replace("162-seventh-replay-20261129-v1", "162-eighth-replay-20261129-v1")
    text = text.replace(str(BASE / PRIOR_PKG.name), str(PKG))
    if name == "layout.py":
        text = exact(text, f'PKG = BASE / "{PRIOR_PKG.name}"', f'PKG = BASE / "{PKG.name}"')
        return exact(exact(text, prior["scope"]["sha256"], SCOPE["sha256"]),
                     prior["guard"]["sha256"], proof["guard"]["sha256"])
    if name == "terminal_bank.py":
        before = prior["terminal"]["terminal_witness"]
        after = scope["terminal"]["terminal_witness"]
        text = exact(exact(text, before["path"], after["path"]), before["sha256"], after["sha256"])
        return exact(text, "TARGET = 70032960", "TARGET = 70040023")
    if name == "close.py":
        text = exact(text, "(70025975,6986)", "(70032961,7063)")
        text = exact(exact(text, 'manifest["bootstrap"]["slot"] == 70025974',
                           'manifest["bootstrap"]["slot"] == 70032960'),
                     'manifest["terminal"]["slot"] == 70032960', 'manifest["terminal"]["slot"] == 70040023')
        return exact(text, "checkpoint slot=70032960 ", "checkpoint slot=70040023 ").replace("seventh ", "eighth ")
    if name == "status162.py":
        text = exact(text, f'FIELD = "{FIELDS[0]}"', f'FIELD = "{FIELDS[1]}"')
        text = exact(text, 'preceding = fleet.get("current_private162_sixth_hourly")',
                     f'preceding = fleet.get("{FIELDS[0]}")')
        text = exact(text, "e4d4cd1c8c1e4428b6802f08b63a44a7", INVOCATION)
        return exact(exact(text, "seventh162_provider.json", "eighth162_provider.json"),
                     "sixth 162 replay or custody changed", "seventh 162 replay or custody changed")
    if name == "launch.py":
        text = text.replace("seventh162_", "eighth162_")
        text = exact(text, "seventh_162_predecessor", "eighth_162_predecessor")
        return exact(exact(text, "seventh_162_accounting", "eighth_162_accounting"),
                     "different sixth interval custody", "different seventh interval custody")
    if name == "fifth162_gate_census.py":
        need(text.count("seventh162_price.py") == 2, "unexpected held-gate census source")
        return text.replace("seventh162_price.py", "eighth162_price.py")
    need(name == "held162_outcome.py", "unexpected predecessor operator member " + name)
    return text


def derive():
    checked_inputs()
    prior, scope, proof = (bind(pin) for pin in (INTERFACE, SCOPE, STATIC))
    pair = bind(PAIR)
    need(scope["previous_interface"] == INTERFACE and scope["previous"] == pair["seventh_closure"]
         and scope["unit"] == UNIT and (scope["first_slot"], scope["last_slot"]) == (SLOTS[0] + 1, SLOTS[1])
         and scope["native_guard_validation"] == STATIC and scope["first_hourly_guard"] == proof["guard"],
         "different qualified eighth scope")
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
         "unexpected eighth operator source set")
    return prior, scope, proof, members


def merged_source():
    repo = HERE.parents[1]
    git = ["/usr/bin/git", "-c", "safe.directory=" + str(repo), "-C", str(repo)]
    paths = [str((HERE / name).relative_to(repo)) for name in (
        "eighth162_operator.py", "eighth162_scope.py", "second_interval.py", "third_inputs.py", "third_interval.py")]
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
    stage = BASE / "operator-source-v2"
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
         "different eighth producer, guard, observation or terminal route")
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
    need(os.geteuid() == 0 and __debug__, "run the eighth operator derivation as the operator")
    os.umask(0o077)
    derived = derive()
    if args.mode == "seal":
        result = prepare(*derived)
    else:
        result = {name: hashlib.sha256(body).hexdigest() for name, body in sorted(derived[-1].items())}
    print(json.dumps(result, sort_keys=True))
