"""Derive and seal only the epoch 162 interval-eleven operator from its qualified predecessor."""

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
from eleventh162_scope import BASE, INTERFACE, LAST, BOOT, PRIOR, PRIOR_PACKAGE, STATIC, UNIT, qualify_inputs, relocate
from eleventh162_source import INVOCATION as IID

PKG = BASE / "operator-54-v1"
FIELD = "current_private162_eleventh_hourly"
SCOPE = BASE / "SCOPE_54.json"


def adapt(name, text, prior, scope, proof):
    text = relocate(text).replace("162-tenth-replay-20261130-v1", "162-eleventh-replay-20261130-v1")
    if name == "layout.py":
        text = exact(exact(text, prior["scope"]["sha256"], reference(SCOPE)["sha256"]),
                     prior["guard"]["sha256"], proof["guard"]["sha256"])
        floor = bind(proof["cases"][0]["plan"])["minimum_free_bytes"]
        text = exact(text, "MIN_FLOOR = 9_470_567_509_909", f"MIN_FLOOR = {floor}")
        return exact(text, '        "minimum_free_bytes": floor,',
                     '        "minimum_free_bytes": floor,\n        "archive_inventory": scope()["archive_inventory"],')
    if name == "terminal_bank.py":
        before = prior["terminal"]["terminal_witness"]
        after = scope["terminal"]["terminal_witness"]
        text = exact(exact(text, before["path"], after["path"]), before["sha256"], after["sha256"])
        return exact(text, "TARGET = 70054025", f"TARGET = {LAST}")
    if name == "close.py":
        text = exact(text, "(70046941,7085)", "(70054026,7123)")
        text = exact(exact(text, 'manifest["bootstrap"]["slot"] == 70046940',
                           'manifest["bootstrap"]["slot"] == 70054025'),
                     'manifest["terminal"]["slot"] == 70054025', 'manifest["terminal"]["slot"] == 70061148')
        return exact(text, "checkpoint slot=70054025 ", "checkpoint slot=70061148 ").replace("tenth ", "eleventh ")
    if name == "status162.py":
        text = exact(text, 'FIELD = "current_private162_tenth_hourly"', f'FIELD = "{FIELD}"')
        text = exact(text, 'preceding = fleet.get("current_private162_ninth_hourly")',
                     'preceding = fleet.get("current_private162_tenth_hourly")')
        text = exact(text, "0ecb7a47332b42bea593762ebdcc09b1", IID)
        return exact(exact(text, "tenth162_provider.json", "eleventh162_provider.json"),
                     "ninth 162 replay or custody changed", "tenth 162 replay or custody changed")
    if name == "launch.py":
        text = text.replace("tenth162_", "eleventh162_")
        text = exact(text, "tenth_162_predecessor", "eleventh_162_predecessor")
        return exact(exact(text, "tenth_162_accounting", "eleventh_162_accounting"),
                     "different ninth interval custody", "different tenth interval custody")
    if name == "fifth162_gate_census.py":
        need(text.count("tenth162_price.py") == 2, "unexpected held-gate census source")
        return text.replace("tenth162_price.py", "eleventh162_price.py")
    need(name == "held162_outcome.py", "unexpected predecessor operator member " + name)
    return text


def derive():
    checked = qualify_inputs()
    prior, scope, proof = (bind(pin) for pin in (INTERFACE, reference(SCOPE), reference(STATIC)))
    pair = checked["pair"]
    need(scope["previous_interface"] == INTERFACE and scope["previous"] == pair["tenth_closure"]
         and scope["unit"] == UNIT and (scope["first_slot"], scope["last_slot"]) == (BOOT + 1, LAST)
         and scope["native_guard_validation"] == reference(STATIC) and scope["first_hourly_guard"] == proof["guard"],
         "different qualified eleventh scope")
    members = derive_members(PRIOR_PACKAGE, prior, scope, proof, adapt)
    return prior, scope, proof, members


def derive_members(prior_package, prior, scope, proof, adapter):
    package = bind(prior["provider"])
    need(package["destination"] == str(prior_package), "different predecessor reader package")
    members = {}
    for row in package["members"]:
        name = row["name"]
        if not name.endswith(".py"):
            continue
        old = prior_package / name
        need(old.parent == prior_package and reference(old)["sha256"] == row["sha256"],
             "changed predecessor operator source")
        text = adapter(name, old.read_text(), prior, scope, proof)
        compile(text, name, "exec")
        members[name] = text.encode()
    need(set(members) == {"layout.py", "close.py", "status162.py", "terminal_bank.py",
                          "launch.py", "fifth162_gate_census.py", "held162_outcome.py"},
         "unexpected predecessor operator source set")
    return members


def merged_source(extra_paths=()):
    repo = HERE.parents[1]
    git = ["/usr/bin/git", "-c", "safe.directory=" + str(repo), "-C", str(repo)]
    paths = [str((HERE / name).relative_to(repo)) for name in (
        "eleventh162_operator.py", "eleventh162_scope.py", "eleventh162_source.py", "second_interval.py", "third_inputs.py", "third_interval.py", *extra_paths)]
    revision = subprocess.check_output([*git, "log", "-1", "--format=%H", "HEAD", "--", *paths],
                                       text=True).strip()
    subprocess.run([*git, "merge-base", "--is-ancestor", revision, "origin/account-updates"], check=True)
    for path in paths:
        need(subprocess.check_output([*git, "show", revision + ":" + path]) == (repo / path).read_bytes(),
             "operator source has not merged " + path)
    return revision


def prepare(prior, scope, proof, members, *, base=BASE, prior_package=PRIOR_PACKAGE, interface=INTERFACE,
            unit=UNIT, field=FIELD, last=LAST, extra_paths=(), generation=1):
    revision = merged_source(extra_paths)
    need(generation in (1, 2), "unknown operator generation")
    pkg = base / f"operator-54-v{generation}"
    scope_path = base / "SCOPE_54.json"
    static = base / "static-proof-v1/NATIVE_GUARD_VALIDATED.json"
    save = runpy.run_path(str(prior_package / "layout.py"))["save"]
    stage = base / f"operator-source-v{generation}"
    stage.mkdir(mode=0o700, exist_ok=True)
    for name, body in members.items():
        save(stage / name, body)
    origin = stage / "ORIGIN.json"
    save(origin, dict(revision=revision, previous=prior["provider"], scope=reference(scope_path), verified_static=reference(static)))
    names = sorted([*members, origin.name])
    deployed = seal({name: (stage / name, 0o444) for name in names}, pkg, save, plan_root=base)
    layout = runpy.run_path(str(pkg / "layout.py"))
    status = runpy.run_path(str(pkg / "status162.py"))
    terminal = runpy.run_path(str(pkg / "terminal_bank.py"))
    guard = bind(proof["cases"][0]["plan"])
    need(layout["scope"]() == scope and layout["sources"]() == scope["profile"]["readonly_projections"]
         and layout["profile"](36) == bind(scope["previous_lease"])["profile"]
         and layout["guard_plan"](guard["invocation_id"], guard["minimum_free_bytes"]) == guard
         and layout["UNIT"] == status["api"]().UNIT == terminal["UNIT"] == unit
         and layout["PKG"] == pkg and status["PKG"] == pkg
         and runpy.run_path(str(pkg/"launch.py"))["SEAL"] == pkg/"deployment-seal-receipt.json"
         and status["FIELD"] == field and terminal["TARGET"] == last
         and terminal["WITNESS"] == Path(scope["terminal"]["terminal_witness"]["path"]),
         "different checkpoint producer, guard, observation or terminal route")
    interface_name = "INTERFACE_54.json" if generation == 1 else "INTERFACE_54_V2.json"
    return save(base / interface_name, dict(
        operator_revision=revision, provider=deployed, scope=reference(scope_path), reader=reference(pkg / "status162.py"),
        unit=unit, field=field, first_slot=scope["first_slot"], last_slot=scope["last_slot"],
        previous=scope["previous"], previous_interface=interface, previous_held=scope["previous_held"],
        previous_grant=scope["previous_grant"], previous_lease=scope["previous_lease"],
        kernel_qualification=scope["kernel_qualification"], gate=proof["hold"], guard=proof["guard"],
        guard_validation=reference(static), bootstrap=scope["bootstrap"], terminal=scope["terminal"]), 0o400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("derive", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "run the eleventh operator derivation as the operator")
    os.umask(0o077)
    derived = derive()
    if args.mode == "seal":
        result = prepare(*derived)
    else:
        result = {name: hashlib.sha256(body).hexdigest() for name, body in sorted(derived[-1].items())}
    print(json.dumps(result, sort_keys=True))
