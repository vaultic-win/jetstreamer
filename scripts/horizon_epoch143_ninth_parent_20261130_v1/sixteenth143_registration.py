"""Qualify and issue an epoch 143 guarded replay on the current cadence."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sixteenth143_prefix as intake
import sixteenth143_price
import sixteenth143_stage as staging
import sixteenth143_writer
import fifteenth143_registration as previous

shared, LOCK, invoke = previous.shared, previous.LOCK, previous.invoke
head, members, signature = previous.head, previous.members, previous.signature
sealed_member, exercise, overlay = previous.sealed_member, previous.exercise, previous.overlay
frozen, persist_members, projection_cases = previous.frozen, previous.persist_members, previous.projection_cases
need, read, save, seal = previous.need, previous.read, previous.save, previous.seal
BASE, UNIT = staging.BASE, staging.UNIT
STATIC = BASE / "SIXTEENTH_STATIC.json"
FIRST, LAST = sixteenth143_price.FIRST, sixteenth143_price.LAST
IID = intake.READER.invocation

SCOPE = SimpleNamespace(name="sixteenth", preceding="fifteenth", base=BASE, unit=UNIT,
                        first=FIRST, last=LAST, iid=IID, static=STATIC, intake=intake,
                        price=sixteenth143_price, writer=sixteenth143_writer,
                        sources=(__file__, intake.__file__, staging.__file__, previous.__file__,
                                 sixteenth143_price.__file__, sixteenth143_writer.__file__,
                                 previous.fifteenth143_writer.__file__))


def revision(scope=SCOPE):
    scope.intake.previous.published_source(*scope.sources)
    return scope.intake.shared.git(HERE.parents[1], "rev-parse", "HEAD").decode().strip()


def static_inputs(scope=SCOPE):
    acceptance = frozen(scope.intake.READER.acceptance)
    info = read(frozen(scope.static))
    contract = read(info["contract"])
    input_pin = frozen(scope.base / f"{scope.name.upper()}_VERIFIED_INPUTS.json")
    accepted = read(input_pin)
    need(info["inputs"] == contract["source_packet"] == input_pin and info["operator"] == contract["operator"]
         and contract["qualified_parent"] == info["qualified_parent"] and read(info["qualified_parent"])["outcome"] == "qualified"
         and info["producer_started"] is False and (contract["bootstrap_slot"], contract["start_slot"], contract["last_slot"])
         == (scope.first - 1, scope.first, scope.last) and contract["unit"] == scope.unit and contract["predecessor_iid"] == scope.iid
         and contract["prefix_acceptance_original"] == accepted["predecessor_acceptance"]
         and contract["prefix_acceptance"]["sha256"] == accepted["predecessor_acceptance"]["sha256"]
         and accepted["predecessor_acceptance"] == acceptance
         and contract["predecessor_terminal"] == read(acceptance)["terminal"]
         and contract["archive_publication_authorized"] is contract["replay_dispatch_authorized"] is False,
         "different static parent, predecessor prefix, checkpoint interval or publication authority")
    guard = sealed_member(info["operator"], f"{scope.name}143_guard.py")
    return info, Path(guard["path"]).read_text()


def build(kind, parent, owner, active, ready, static, rev, guard, scratch, expected=None, *, scope=SCOPE):
    inherited = members(parent)
    if kind == "price":
        target, files = scope.price.derive(inherited, parent, static, rev, guard)
    else:
        target, files = scope.writer.derive(inherited, owner, active, ready, static, rev, guard)
    digests = signature(files)
    need(expected is None or expected == digests, "different qualified " + kind + " members")
    stage = scratch / (target.name + "-" + rev + "-" + parent["sha256"][:12])
    deployed = persist_members(stage, files, Path(parent["path"]).parent)
    package = seal(target, deployed, stage / "DEPLOY.json")
    need(signature(members(package)) == digests, "sealed " + kind + " differs from its qualified bytes or modes")
    return package, digests


def writer_checks(package, owner, version, static, *, fixture=False, scope=SCOPE):
    directory = Path(package["path"]).parent
    fleet_ref = head()
    fleet = read(fleet_ref)
    api = runpy.run_path(str(directory / "status_cycle.py"))
    pop, view = api["hourly_population"], api[f"{scope.name}_hourly143"]
    parent = fleet[view.previous.PROFILE.field]
    contract = read(static["contract"])
    need(view.PROFILE.unit == scope.unit and view.PROFILE.contract == static["contract"]
         and (view.PROFILE.bootstrap, view.PROFILE.terminal) == (scope.first - 1, scope.last), "different checkpoint cadence reader")
    prefix = view.predecessor(contract, parent)
    need(prefix["producer_invocation_id"] == scope.iid and prefix["terminal"] == contract["predecessor_terminal"],
         "predecessor terminal and independent reader differ")
    context = SimpleNamespace(fleet=fleet, fleet_ref=fleet_ref, sample_ref=parent["observer"])
    rows = pop.census(context)
    pop.recheck_all(rows)
    need(rows[-1] == (view.PROFILE, None) and rows[-2][0] == view.previous.PROFILE
         and rows[-2][1]["held_owner"] == parent["held_owner"] and rows[-2][1]["native_terminal"] == parent["native_terminal"],
         "predecessor cadence history or checkpoint prestart census changed")
    protected, closed = api[f"transition_v{version}"].native_assignments(fleet)
    need(closed[view.previous.PROFILE.unit] == scope.iid and scope.unit not in protected and scope.unit not in closed,
         "different predecessor or checkpoint native owner")
    status, = (row["current_authenticated_status_receipt"] for row in fleet["epochs"] if row["epoch"] == 143)
    need(view.baseline(status) == status, "changed epoch 143 public status lineage")
    cmd = [sys.executable, "-IB", str(directory / "status_cycle.py"), f"--check-v{version}-handoff",
           fleet_ref["path"], fleet_ref["sha256"]]
    handoff = json.loads(subprocess.check_output(cmd, text=True, timeout=240))
    need(handoff["package"] == package and handoff["old_owner"] == owner and handoff["fleet"] == fleet_ref
         and handoff["protected_private_assignments"] == protected and handoff["terminal_private_invocations"] == closed
         and handoff[f"{scope.name}_hourly143_contract"] == static["contract"]
         and handoff[f"{scope.name}_hourly143_operator"] == static["operator"]
         and handoff[f"{scope.name}_hourly143_prefix"] == contract["prefix_acceptance"]
         and handoff[f"{scope.name}_hourly143_guard"] == frozen(directory / f"{scope.name}143_guard.py")
         and handoff[f"{scope.name}_hourly143_reader"] == frozen(directory / f"{scope.name}_hourly143.py")
         and handoff["config"] == fleet["sole_next_observer"] and handoff["timer"] == fleet["sole_next_timer"],
         "ordinary handoff lost the observer, a native assignment or a checkpoint enrollment member")
    result = dict(fleet=fleet_ref, handoff=handoff, public_baseline=status, **{f"closed_{scope.preceding}": scope.iid})
    if fixture:
        result["projection"] = projection_cases(view, pop, fleet, parent, status)
        foreign = dict(parent, native_terminal=dict(parent["native_terminal"], invocation_id="f"*32))
        try:
            view.predecessor(contract, foreign)
        except (ValueError, RuntimeError, AssertionError):
            result[f"rejected_foreign_{scope.preceding}_terminal"] = True
        else:
            raise ValueError("checkpoint reader accepted a foreign predecessor terminal")
    return result


def price_checks(package, owner, fleet, scope=SCOPE):
    ordinary = invoke(package, "whole_roster")
    preceding = ordinary[f"{scope.preceding}_hourly_143_accounting"]
    need(ordinary["package"] == package and ordinary["writer"] == owner and ordinary["fleet"] == fleet
         and ordinary[f"{scope.name}_hourly_143_accounting"] == dict(phase="prepared", owner=None, charged=False)
         and preceding["phase"] == "drained" and preceding["owner"]["iid"] == scope.iid and not preceding["charged"],
         "wrong prestart census or predecessor ownership")
    quote = invoke(package, f"{scope.name}143_roster")
    row, budget = quote[f"{scope.name}_hourly_143_accounting"], quote[f"{scope.name}143_physical"]
    actors = quote["base_169"]["native"]["observed_actors"]
    need(quote["package"] == package and quote["writer"] == owner and quote["fleet"] == fleet
         and row["charged"] and row["phase"] == "prospective" and row["owner"] is None
         and row["preceding"]["iid"] == scope.iid and row["additional_cpu"] == row["additional_ram"] == 0
         and row["combined_ram"] == 41 << 30 and row["remaining_runway"] + row["current_tree"] == 60 << 30
         and budget["candidate"] == row["remaining_runway"] + (64 << 20)
         and budget["guard_floor"] == budget["inventory"]["minimum"] and budget["required"] == quote["required_home"]
         and {actor["unit"] for actor in actors} == {item["unit"] for item in budget["active"]}
         and quote["fits"] == (min(quote["home_margin"], quote["ram_margin"]) >= 0),
         "wrong checkpoint runway, compute envelope or active sibling")
    publisher = quote["publication172_allocation"]
    need(publisher == ordinary["publication172_allocation"], "epoch 172 publisher changed during qualification")
    if publisher["charged"]:
        need(publisher["additional_home"] == budget["auxiliaries"].get(publisher["unit"])
             and quote["publication172_geometry"]["package"] == package,
             "prospective replay lost or duplicated epoch 172 publisher metadata")
    return dict(fleet=fleet, idle=ordinary[f"{scope.name}_hourly_143_accounting"], prospective=row, physical=budget,
                fits=quote["fits"], home_margin=quote["home_margin"], ram_margin=quote["ram_margin"])


def qualify(current, rev, scope=SCOPE):
    _, price_dir, prior, version, owner, active, ready = current
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "private mount namespace required")
    static, guard = static_inputs(scope)
    scratch = Path("/tmp")
    subprocess.run(["mount", "--make-rprivate", "/"], check=True)
    subprocess.run(["mount", "-t", "tmpfs", "-o", "size=96M,noswap,nodev,nosuid,mode=0700", "tmpfs", str(scratch)], check=True)
    for family in (price_dir.parent, Path(ready["package"]["path"]).parent.parent):
        overlay(scratch, family)
    price, price_members = build("price", prior, owner, active, ready, static, rev, guard, scratch, scope=scope)
    writer, writer_members = build("writer", ready["package"], owner, active, ready, static, rev, guard, scratch, scope=scope)
    fleet = head()
    priced = price_checks(price, owner, fleet, scope)
    checked = writer_checks(writer, owner, version + 1, static, fixture=True, scope=scope)
    need(checked["fleet"] == fleet, "cadence turned over during qualification")
    isolated = exercise(scratch, save(scratch / f"{scope.name.upper()}_HANDOFF.json", checked["handoff"]), active["new"],
                        Path(ready["package"]["path"]).parent, Path(writer["path"]).parent, LOCK, fleet,
                        cutover_timeout=getattr(scope, "fixture_cutover_timeout", 150))
    need(isolated["exact_cli_exit"] == 0 and isolated["fixture_lock_transferred"] and not isolated["production_lock_transferred"]
         and isolated["source_clock"] == isolated["end_clock"], "private cutover failed to preserve clock or incumbents")
    endpoints, handoff = isolated["endpoints"], checked["handoff"]
    need(endpoints["publication167"] == handoff["protected_167_publisher"]
         and endpoints["assembly167"] == handoff["epoch167_assembly_owner"],
         "different epoch 167 publisher or assembly across the private handoff")
    if "publication172" in ready:
        need(endpoints["publication172"] == handoff["protected_172_publisher"],
             "different epoch 172 publisher across the private handoff")
    record = dict(source=rev, static=frozen(scope.static), price_parent=prior, writer_parent=owner, writer_package=ready["package"],
                  fixture_price=price, fixture_writer=writer, price_members=price_members, writer_members=writer_members,
                  price=priced, writer=checked, cutover=isolated, isolated=True, production_started=False)
    return save(scope.base / f"{scope.name.upper()}_REGISTRATION_QA_{time.time_ns()}.json", record)


def issue(mode, current, rev, proof, scope=SCOPE):
    _, _, active_price, version, owner, active, ready = current
    path = Path(proof["path"])
    need(path.parent == scope.base and re.fullmatch(rf"{scope.name.upper()}_REGISTRATION_QA_[0-9]+\.json", path.name) and frozen(path) == proof,
         "wrong checkpoint qualification receipt")
    passed = read(proof)
    need(passed["source"] == rev and passed["isolated"] and not passed["production_started"]
         and passed["writer_parent"] == owner and passed["writer_package"] == ready["package"]
         and passed["static"] == frozen(scope.static) and passed["cutover"]["exact_cli_exit"] == 0
         and passed["cutover"]["fixture_lock_transferred"] and not passed["cutover"]["production_lock_transferred"],
         "different source, writer parent or qualified package")
    prior = passed["price_parent"]
    static, guard = static_inputs(scope)
    if mode == "issue-price":
        if active_price != prior:
            need(active_price["path"] == passed["fixture_price"]["path"] and signature(members(active_price)) == passed["price_members"],
                 "different active price after qualification")
            return active_price
        return build("price", prior, owner, active, ready, static, rev, guard, scope.base, passed["price_members"], scope=scope)[0]
    need(active_price["path"] == passed["fixture_price"]["path"] and signature(members(active_price)) == passed["price_members"],
         "install the qualified checkpoint price before the writer")
    if mode == "issue-writer":
        return build("writer", ready["package"], owner, active, ready, static, rev, guard, scope.base, passed["writer_members"], scope=scope)[0]
    writer = frozen(Path(passed["fixture_writer"]["path"]))
    need(signature(members(writer)) == passed["writer_members"], "installed writer differs from qualified package")
    checked = writer_checks(writer, owner, version + 1, static, scope=scope)
    return save(scope.base / f"{scope.name.upper()}_WRITER_HANDOFF_{time.time_ns()}.json", checked["handoff"])


def main(scope=SCOPE):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("parents", "qualify", "issue-price", "issue-writer", "ready"))
    parser.add_argument("--proof", nargs=2, metavar=("PATH", "SHA256"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "requires privileged receipt access")
    if args.mode == "parents":
        pv, _, price, wv, owner, _, _ = shared.current()
        return dict(price_version=pv, price=price, writer_version=wv, writer=owner)
    rev = revision(scope)
    if args.mode == "qualify" and not getattr(scope, "qualification_holds_operation_lock", True):
        # qualify() requires private mounts. Issuance still validates the live parents under LOCK.
        return qualify(shared.current(), rev, scope)
    with LOCK.open("rb") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        if args.mode == "qualify":
            return qualify(shared.current(), rev, scope)
        need(args.proof, "qualified package proof required")
        return issue(args.mode, shared.current(), rev, dict(zip(("path", "sha256"), args.proof, strict=True)), scope)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True), flush=True)
