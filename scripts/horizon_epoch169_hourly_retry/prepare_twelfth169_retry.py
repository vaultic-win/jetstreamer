"""Seal a separate private epoch 169 retry operator from the qualified native build."""
import argparse
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]

import checkpoint169_after_73361960 as original
from following_prepare import git, need, read, reference
from native_twelfth169_retry import BASE, SOURCE
from verify_twelfth169_retry import OPERATOR, ROOT, verified_predecessors

OLD_ROUTE = original.Route
OLD_INTERFACE = {"path": str(ROOT / "INTERFACE_48.json"),
                 "sha256": "6192ee328be37b0778e3d3ceae2ca5771030ea37b07ff7e5ac5fd679c85610a6"}
NATIVE_REVISION = "cf2845cc226bca40b2cf795faad305ca1384f294"
KEY = original.KEY + "_retry"
ACCOUNT = original.ACCOUNT + "_retry"


class Route(OLD_ROUTE):
    base, run = BASE, OLD_ROUTE.run.with_name(BASE.name)
    unit = OLD_ROUTE.unit.replace("-v1.service", "-v2.service")
    alias = OLD_ROUTE.alias.removesuffix("-v1") + "-v2"
    field = OLD_ROUTE.field + "_retry"
    pkg = BASE / "operator-48-v1"


def move(text):
    return text.replace(ROOT.name.removeprefix("epoch"), BASE.name.removeprefix("epoch")).replace(
        OLD_ROUTE.alias, Route.alias)


def sources(old_scope, old_layout, hold):
    profile = json.loads(move(json.dumps(old_scope["profile"])))
    for row, old in zip(profile["readonly_projections"], old_layout["sources"](), strict=True):
        if old["source"] == old_scope["first_hourly_gate"]["path"]:
            row.update(source=hold["path"], identity=old_layout["identity"](hold["path"]))
        elif old["source"] != str(ROOT / "barrier"):
            row["source"] = old["source"]
    return profile


def members(seal, info, scope, guard, one):
    files = {}
    for member in seal["members"]:
        name = member["name"]
        if not name.endswith(".py"):
            continue
        path = OPERATOR / name
        need(reference(path)["sha256"] == member["sha256"], f"Changed original operator {name}")
        text = move(path.read_text())
        if name == "layout.py":
            text = one(text, info["scope"]["sha256"], scope["sha256"])
            text = one(text, info["guard"]["sha256"], guard["sha256"])
        elif name in ("launch.py", "status169.py"):
            text = text.replace(original.KEY, KEY).replace(original.KEY.upper(), KEY.upper())
            text = text.replace(original.ACCOUNT, ACCOUNT)
            text = text.replace("checkpoint-73361960-fleet-price-v1", "checkpoint-73361960-retry-fleet-price-v1")
        if name == "status169.py":
            text = one(text, f'FIELD = "{OLD_ROUTE.field}"', f'FIELD = "{Route.field}"')
            anchor = "    model = l.scope()"
            text = one(text, anchor, anchor + f'''
    pin = model["retry_predecessors"]["failed_attempt"]
    stopped = l.bound(pin)
    drained = fleet.get({OLD_ROUTE.field!r})
    l.need(drained and drained["phase"] == "terminal" and stopped["no_grant"]
           and drained["producer_invocation_id"] == stopped["invocation"]
           and drained["unit"]["Id"] == stopped["unit"] == {OLD_ROUTE.unit!r}
           and drained["held_owner"] == stopped["held"] and drained["terminal"] == stopped["pid1"]
           and drained["unreleased_guard_closure"] == pin and not stopped["resource_credit_bytes"],
           "Missing original 169 no-grant closure")
    l.bound(model["retry_predecessors"]["peer_guard_drain"])''')
        elif name == "close.py":
            text = text.replace("169-from-73361960-readback", "169-from-73361960-retry-readback")
        compile(text, name, "exec")
        files[name] = text
    need(set(files) == {"layout.py", "status169.py", "launch.py", "terminal_bank.py", "close.py", "held169_outcome.py"},
         "Incomplete retry operator")
    return files


def prepare(completion, revision):
    for path in (Path(__file__).resolve(), HERE / "checkpoint169_after_73286733.py"):
        need(path.read_bytes() == git(SOURCE, "show", f"{revision}:{path.relative_to(SOURCE)}"),
             f"Unpublished package input {path.name}")
    git(SOURCE, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    previous = verified_predecessors()
    info = read(OLD_INTERFACE)
    model = read(info["scope"])
    old_layout = runpy.run_path(str(OPERATOR / "layout.py"))
    sealed = read(info["provider"])
    api, job, summary = original.shared.native_inputs(completion, base=BASE, package=original.build.STAGE,
                                                      operator=original.INPUT_SEAL,
                                                      pair_ref=original.common.pinned(original.INPUT / "PREFETCH_PAIR.json",
                                                                                     original.build.PAIR),
                                                      native_base=NATIVE_REVISION)
    need(read(summary["settings"])["retry_predecessors"] == previous, "Native build used different retry evidence")
    save = old_layout["save"]
    seal, validation = original.shared.static(completion, api, job, summary, save, route=Route)
    proof = read(validation)
    scope = dict(model, unit=Route.unit, source_commit=revision, native_source=job["source_revision"],
                 guard_deployment=seal, native_guard_validation=validation,
                 first_hourly_gate=proof["hold"], first_hourly_guard=proof["guard"],
                 profile=sources(model, old_layout, proof["hold"]), retry_predecessors=previous)
    scope_ref = save(BASE / "SCOPE_48.json", scope, 0o400)
    texts = members(sealed, info, scope_ref, proof["guard"], original.common.one)
    layout = {"__name__": "retry_fixture"}
    exec(compile(texts["layout.py"], "layout.py", "exec"), layout)
    need(layout["UNIT"] == Route.unit and layout["RUN"] == Route.run and layout["PKG"] == Route.pkg
         and layout["ALLOW"] == BASE / "barrier/allow" and layout["IMAGE"] != old_layout["IMAGE"]
         and layout["DONOR"] == old_layout["DONOR"] and layout["DONOR_SHA"] == old_layout["DONOR_SHA"]
         and layout["profile"](44) == old_layout["profile"](44) and layout["scope"]() == scope
         and layout["sources"]() == scope["profile"]["readonly_projections"], "Different retry package projection")
    stage = BASE / "operator-48-source"
    stage.mkdir(mode=0o700, exist_ok=True)
    node = stage.lstat()
    need(stage.resolve(strict=True) == stage and node.st_uid == 0 and not node.st_mode & 0o077,
         "Unsafe retry operator workspace")
    entries = {}
    for name, content in texts.items():
        path = stage / name
        save(path, content.encode())
        entries[name] = path, 0o444
    origin = stage / "ORIGIN.json"
    save(origin, dict(source_commit=revision, original_interface=OLD_INTERFACE, scope=scope_ref,
                      retry_predecessors=previous, native_validation=validation))
    entries[origin.name] = origin, 0o444
    provider = original.common.prior.shared.seal(entries, Route.pkg, save, BASE)
    return save(BASE / "INTERFACE_48.json",
                dict(info, field=Route.field, unit=Route.unit, scope=scope_ref, provider=provider,
                     reader=reference(Route.pkg / "status169.py"), gate=proof["hold"], guard=proof["guard"],
                     guard_validation=validation, original_interface=OLD_INTERFACE, retry_predecessors=previous), 0o400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("completion", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("revision")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "Use the privileged package operator")
    os.umask(0o077)
    print(json.dumps(prepare({"path": str(args.completion), "sha256": args.sha256}, args.revision), sort_keys=True))
