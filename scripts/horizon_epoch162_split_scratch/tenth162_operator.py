"""Derive and seal only the epoch 162 interval-ten operator from its qualified predecessor."""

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
from tenth162_scope import BASE, INTERFACE, LAST, BOOT, PRIOR, PRIOR_PACKAGE, STATIC, UNIT, qualify_inputs, relocate
from tenth162_source import IID

PKG = BASE / "operator-54-v1"
FIELD = "current_private162_tenth_hourly"
SCOPE = BASE / "SCOPE_54.json"


def adapt(name, text, prior, scope, proof):
    text = relocate(text).replace("162-ninth-replay-20261130-v1", "162-tenth-replay-20261130-v1")
    if name == "layout.py":
        return exact(exact(text, prior["scope"]["sha256"], reference(SCOPE)["sha256"]),
                     prior["guard"]["sha256"], proof["guard"]["sha256"])
    if name == "terminal_bank.py":
        before = prior["terminal"]["terminal_witness"]
        after = scope["terminal"]["terminal_witness"]
        text = exact(exact(text, before["path"], after["path"]), before["sha256"], after["sha256"])
        return exact(text, "TARGET = 70046940", f"TARGET = {LAST}")
    if name == "close.py":
        text = exact(text, "(70040024,6917)", "(70046941,7085)")
        text = exact(exact(text, 'manifest["bootstrap"]["slot"] == 70040023',
                           'manifest["bootstrap"]["slot"] == 70046940'),
                     'manifest["terminal"]["slot"] == 70046940', 'manifest["terminal"]["slot"] == 70054025')
        return exact(text, "checkpoint slot=70046940 ", "checkpoint slot=70054025 ").replace("ninth ", "tenth ")
    if name == "status162.py":
        text = exact(text, 'FIELD = "current_private162_ninth_hourly"', f'FIELD = "{FIELD}"')
        text = exact(text, 'preceding = fleet.get("current_private162_eighth_hourly")',
                     'preceding = fleet.get("current_private162_ninth_hourly")')
        text = exact(text, "26057698abea4e68b32b32ac5e612426", IID)
        return exact(exact(text, "ninth162_provider.json", "tenth162_provider.json"),
                     "eighth 162 replay or custody changed", "ninth 162 replay or custody changed")
    if name == "launch.py":
        text = text.replace("ninth162_", "tenth162_")
        text = exact(text, "ninth_162_predecessor", "tenth_162_predecessor")
        return exact(exact(text, "ninth_162_accounting", "tenth_162_accounting"),
                     "different eighth interval custody", "different ninth interval custody")
    if name == "fifth162_gate_census.py":
        need(text.count("ninth162_price.py") == 2, "unexpected held-gate census source")
        return text.replace("ninth162_price.py", "tenth162_price.py")
    need(name == "held162_outcome.py", "unexpected predecessor operator member " + name)
    return text


def derive():
    checked = qualify_inputs()
    prior, scope, proof = (bind(pin) for pin in (INTERFACE, reference(SCOPE), reference(STATIC)))
    pair = checked["pair"]
    need(scope["previous_interface"] == INTERFACE and scope["previous"] == pair["ninth_closure"]
         and scope["unit"] == UNIT and (scope["first_slot"], scope["last_slot"]) == (BOOT + 1, LAST)
         and scope["native_guard_validation"] == reference(STATIC) and scope["first_hourly_guard"] == proof["guard"],
         "different qualified tenth scope")
    package = bind(prior["provider"])
    need(package["destination"] == str(PRIOR_PACKAGE), "different predecessor reader package")
    members = {}
    for row in package["members"]:
        name = row["name"]
        if not name.endswith(".py"):
            continue
        old = PRIOR_PACKAGE / name
        need(old.parent == PRIOR_PACKAGE and reference(old)["sha256"] == row["sha256"],
             "changed predecessor operator source")
        text = adapt(name, old.read_text(), prior, scope, proof)
        compile(text, name, "exec")
        members[name] = text.encode()
    need(set(members) == {"layout.py", "close.py", "status162.py", "terminal_bank.py",
                          "launch.py", "fifth162_gate_census.py", "held162_outcome.py"},
         "unexpected tenth operator source set")
    return prior, scope, proof, members


def merged_source():
    repo = HERE.parents[1]
    git = ["/usr/bin/git", "-c", "safe.directory=" + str(repo), "-C", str(repo)]
    paths = [str((HERE / name).relative_to(repo)) for name in (
        "tenth162_operator.py", "tenth162_scope.py", "tenth162_source.py", "second_interval.py", "third_inputs.py", "third_interval.py")]
    revision = subprocess.check_output([*git, "log", "-1", "--format=%H", "HEAD", "--", *paths],
                                       text=True).strip()
    subprocess.run([*git, "merge-base", "--is-ancestor", revision, "origin/account-updates"], check=True)
    for path in paths:
        need(subprocess.check_output([*git, "show", revision + ":" + path]) == (repo / path).read_bytes(),
             "operator source has not merged " + path)
    return revision


def prepare(prior, scope, proof, members):
    revision = merged_source()
    save = runpy.run_path(str(PRIOR_PACKAGE / "layout.py"))["save"]
    stage = BASE / "operator-source-v1"
    stage.mkdir(mode=0o700, exist_ok=True)
    for name, body in members.items():
        save(stage / name, body)
    origin = stage / "ORIGIN.json"
    save(origin, dict(revision=revision, previous=prior["provider"], scope=reference(SCOPE), verified_static=reference(STATIC)))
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
         and layout["PKG"] == PKG and status["PKG"] == PKG
         and runpy.run_path(str(PKG/"launch.py"))["SEAL"] == PKG/"deployment-seal-receipt.json"
         and status["FIELD"] == FIELD and terminal["TARGET"] == LAST
         and terminal["WITNESS"] == Path(scope["terminal"]["terminal_witness"]["path"]),
         "different tenth producer, guard, observation or terminal route")
    return save(BASE / "INTERFACE_54.json", dict(
        operator_revision=revision, provider=deployed, scope=reference(SCOPE), reader=reference(PKG / "status162.py"),
        unit=UNIT, field=FIELD, first_slot=scope["first_slot"], last_slot=scope["last_slot"],
        previous=scope["previous"], previous_interface=INTERFACE, previous_held=scope["previous_held"],
        previous_grant=scope["previous_grant"], previous_lease=scope["previous_lease"],
        kernel_qualification=scope["kernel_qualification"], gate=proof["hold"], guard=proof["guard"],
        guard_validation=reference(STATIC), bootstrap=scope["bootstrap"], terminal=scope["terminal"]), 0o400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("derive", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "run the tenth operator derivation as the operator")
    os.umask(0o077)
    derived = derive()
    if args.mode == "seal":
        result = prepare(*derived)
    else:
        result = {name: hashlib.sha256(body).hexdigest() for name, body in sorted(derived[-1].items())}
    print(json.dumps(result, sort_keys=True))
