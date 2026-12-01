"""Qualify, issue and recheck the tenth epoch 143 enrollment on its actual shared parents."""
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
SCRIPTS = HERE.parent
REPO = SCRIPTS.parent
PREVIOUS = SCRIPTS / "horizon_epoch143_bounded_entry_20261126_v1/writer"
CHECKPOINT = SCRIPTS / "horizon_epoch170_checkpoint_suffix"
sys.path[:0] = list(map(str, (HERE, PREVIOUS, CHECKPOINT, SCRIPTS / "horizon_epoch169_hourly_retry")))
import tenth143_prefix as predecessor
import tenth143_price
import tenth143_writer
from tenth143_inputs import ACCEPTED, FIRST, LAST
from sixth143_launch_members import sealed_member
from tenth143_writer import BASE
from checkpoint169_registration import shared
from fifth143_registration import LOCK, invoke, projection_cases
from fourth143_registration import head, members, signature
from following_prepare import git, need, read, save, seal
from fixture_writer_cutover import exercise
from qualify_adjacent_hourly170 import overlay
from stage_adjacent_hourly170 import frozen, persist_members

STATIC = BASE / "TENTH_STATIC.json"
UNIT = "horizon-qualify-143-tenth-hourly-20261130-v1.service"
IID = predecessor.READER.invocation


def revision():
    sources = [HERE / (name + ".py") for name in (
        "tenth143_registration", "tenth143_writer", "tenth143_price", "tenth143_prefix", "tenth143_inputs", "tenth143_stage")]
    sources += [SCRIPTS/"horizon_epoch143_ninth_parent_20261130_v1"/(name+".py") for name in (
        "ninth143_writer","ninth143_price","ninth143_predecessor","ninth143_inputs")]
    sources += [SCRIPTS/"horizon_epoch143_seventh_parent_20261130_v1"/(name+".py") for name in (
        "seventh143_writer","seventh143_price","seventh143_predecessor","seventh143_inputs")]
    sources += [SCRIPTS/"horizon_epoch143_sixth_parent_20261130_v1"/(name+".py") for name in (
        "sixth143_writer","sixth143_price","sixth143_transition","sixth143_launch_members","sixth143_parent","sixth143_inputs")]
    sources += [PREVIOUS / (name + ".py") for name in ("fifth143_registration", "fourth143_registration")]
    sources += [CHECKPOINT / (name + ".py") for name in ("fixture_writer_cutover", "stage_adjacent_hourly170",
                                                         "qualify_adjacent_hourly170", "following_prepare")]
    paths = [str(path.relative_to(REPO)) for path in sources]
    rev = git(REPO, "log", "-1", "--format=%H", "HEAD", "--", *paths).decode().strip()
    git(REPO, "merge-base", "--is-ancestor", rev, "origin/account-updates")
    for path, name in zip(sources, paths, strict=True):
        need(git(REPO, "show", rev + ":" + name) == path.read_bytes(), "unpublished " + name)
    return rev


def static_inputs():
    info = read(frozen(STATIC))
    contract = read(info["contract"])
    input_pin = frozen(BASE / "TENTH_VERIFIED_INPUTS.json")
    accepted = read(input_pin)
    need(info["inputs"] == contract["source_packet"] == input_pin and info["operator"] == contract["operator"]
         and contract["qualified_parent"] == info["qualified_parent"] and read(info["qualified_parent"])["outcome"] == "qualified"
         and info["producer_started"] is False and (contract["bootstrap_slot"], contract["start_slot"], contract["last_slot"])
         == (FIRST - 1, FIRST, LAST) and contract["unit"] == UNIT and contract["predecessor_iid"] == IID
         and contract["prefix_acceptance_original"] == accepted["predecessor_acceptance"]
         and contract["prefix_acceptance"]["sha256"] == accepted["predecessor_acceptance"]["sha256"]
         and accepted["predecessor_acceptance"] == ACCEPTED
         and contract["predecessor_terminal"] == read(ACCEPTED)["terminal"]
         and contract["archive_publication_authorized"] is contract["replay_dispatch_authorized"] is False,
         "different static parent, ninth prefix, tenth interval or publication authority")
    guard = sealed_member(info["operator"], "tenth143_guard.py")
    return info, Path(guard["path"]).read_text()


def build(kind, parent, owner, active, ready, static, rev, guard, scratch, expected=None):
    inherited = members(parent)
    if kind == "price":
        target, files = tenth143_price.derive(inherited, parent, static, rev, guard)
    else:
        target, files = tenth143_writer.derive(inherited, owner, active, ready, static, rev, guard)
    digests = signature(files)
    need(expected is None or expected == digests, "different qualified " + kind + " members")
    stage = scratch / (target.name + "-" + rev + "-" + parent["sha256"][:12])
    deployed = persist_members(stage, files, Path(parent["path"]).parent)
    package = seal(target, deployed, stage / "DEPLOY.json")
    need(signature(members(package)) == digests, "sealed " + kind + " differs from its qualified bytes or modes")
    return package, digests


def writer_checks(package, owner, version, static, *, fixture=False):
    directory = Path(package["path"]).parent
    fleet_ref = head()
    fleet = read(fleet_ref)
    api = runpy.run_path(str(directory / "status_cycle.py"))
    pop, view = api["hourly_population"], api["tenth_hourly143"]
    parent = fleet[view.previous.PROFILE.field]
    contract = read(static["contract"])
    need(view.PROFILE.unit == UNIT and view.PROFILE.contract == static["contract"]
         and (view.PROFILE.bootstrap, view.PROFILE.terminal) == (FIRST - 1, LAST), "different tenth cadence reader")
    prefix = view.predecessor(contract, parent)
    need(prefix["producer_invocation_id"] == IID and prefix["terminal"] == contract["predecessor_terminal"],
         "ninth terminal and independent reader differ")
    context = SimpleNamespace(fleet=fleet, fleet_ref=fleet_ref, sample_ref=parent["observer"])
    rows = pop.census(context)
    pop.recheck_all(rows)
    need(rows[-1] == (view.PROFILE, None) and rows[-2][0] == view.previous.PROFILE
         and rows[-2][1]["held_owner"] == parent["held_owner"] and rows[-2][1]["native_terminal"] == parent["native_terminal"],
         "ninth cadence history or tenth prestart census changed")
    protected, closed = api[f"transition_v{version}"].native_assignments(fleet)
    need(closed[view.previous.PROFILE.unit] == IID and UNIT not in protected and UNIT not in closed,
         "different ninth or tenth native owner")
    status, = (row["current_authenticated_status_receipt"] for row in fleet["epochs"] if row["epoch"] == 143)
    need(view.baseline(status) == status, "changed epoch 143 public status lineage")
    cmd = [sys.executable, "-IB", str(directory / "status_cycle.py"), f"--check-v{version}-handoff",
           fleet_ref["path"], fleet_ref["sha256"]]
    handoff = json.loads(subprocess.check_output(cmd, text=True, timeout=240))
    need(handoff["package"] == package and handoff["old_owner"] == owner and handoff["fleet"] == fleet_ref
         and handoff["protected_private_assignments"] == protected and handoff["terminal_private_invocations"] == closed
         and handoff["tenth_hourly143_contract"] == static["contract"]
         and handoff["tenth_hourly143_operator"] == static["operator"]
         and handoff["tenth_hourly143_prefix"] == contract["prefix_acceptance"]
         and handoff["tenth_hourly143_guard"] == frozen(directory / "tenth143_guard.py")
         and handoff["tenth_hourly143_reader"] == frozen(directory / "tenth_hourly143.py")
         and handoff["config"] == fleet["sole_next_observer"] and handoff["timer"] == fleet["sole_next_timer"],
         "ordinary handoff lost the observer, a native assignment or a tenth enrollment member")
    result = dict(fleet=fleet_ref, handoff=handoff, public_baseline=status, closed_ninth=IID)
    if fixture:
        result["projection"] = projection_cases(view, pop, fleet, parent, status)
        foreign = dict(parent, native_terminal=dict(parent["native_terminal"], invocation_id="f"*32))
        try:
            view.predecessor(contract, foreign)
        except (ValueError, RuntimeError, AssertionError):
            result["rejected_foreign_ninth_terminal"] = True
        else:
            raise ValueError("tenth reader accepted a foreign ninth terminal")
    return result


def price_checks(package, owner, fleet):
    ordinary = invoke(package, "whole_roster")
    ninth = ordinary["ninth_hourly_143_accounting"]
    need(ordinary["package"] == package and ordinary["writer"] == owner and ordinary["fleet"] == fleet
         and ordinary["tenth_hourly_143_accounting"] == dict(phase="prepared", owner=None, charged=False)
         and ninth["phase"] == "drained" and ninth["owner"]["iid"] == IID and not ninth["charged"],
         "wrong prestart census or ninth ownership")
    quote = invoke(package, "tenth143_roster")
    row, budget = quote["tenth_hourly_143_accounting"], quote["tenth143_physical"]
    actors = quote["base_169"]["native"]["observed_actors"]
    need(quote["package"] == package and quote["writer"] == owner and quote["fleet"] == fleet
         and row["charged"] and row["phase"] == "prospective" and row["owner"] is None
         and row["preceding"]["iid"] == IID and row["additional_cpu"] == row["additional_ram"] == 0
         and row["combined_ram"] == 41 << 30 and row["remaining_runway"] + row["current_tree"] == 60 << 30
         and budget["candidate"] == row["remaining_runway"] + (64 << 20)
         and budget["guard_floor"] == budget["inventory"]["minimum"] and budget["required"] == quote["required_home"]
         and {actor["unit"] for actor in actors} == {item["unit"] for item in budget["active"]}
         and quote["fits"] == (min(quote["home_margin"], quote["ram_margin"]) >= 0),
         "wrong tenth runway, compute envelope or active sibling")
    return dict(fleet=fleet, idle=ordinary["tenth_hourly_143_accounting"], prospective=row, physical=budget,
                fits=quote["fits"], home_margin=quote["home_margin"], ram_margin=quote["ram_margin"])


def qualify(current, rev):
    _, price_dir, prior, version, owner, active, ready = current
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "private mount namespace required")
    static, guard = static_inputs()
    scratch = Path("/tmp")
    subprocess.run(["mount", "--make-rprivate", "/"], check=True)
    subprocess.run(["mount", "-t", "tmpfs", "-o", "size=96M,noswap,nodev,nosuid,mode=0700", "tmpfs", str(scratch)], check=True)
    for family in (price_dir.parent, Path(ready["package"]["path"]).parent.parent):
        overlay(scratch, family)
    price, price_members = build("price", prior, owner, active, ready, static, rev, guard, scratch)
    writer, writer_members = build("writer", ready["package"], owner, active, ready, static, rev, guard, scratch)
    fleet = head()
    priced = price_checks(price, owner, fleet)
    checked = writer_checks(writer, owner, version + 1, static, fixture=True)
    need(checked["fleet"] == fleet, "cadence turned over during qualification")
    isolated = exercise(scratch, save(scratch / "TENTH_HANDOFF.json", checked["handoff"]), active["new"],
                        Path(ready["package"]["path"]).parent, Path(writer["path"]).parent, LOCK, fleet)
    need(isolated["exact_cli_exit"] == 0 and isolated["fixture_lock_transferred"] and not isolated["production_lock_transferred"]
         and isolated["source_clock"] == isolated["end_clock"], "private cutover failed to preserve clock or incumbents")
    endpoints, handoff = isolated["endpoints"], checked["handoff"]
    need(endpoints["publication167"] == handoff["protected_167_publisher"]
         and endpoints["assembly167"] == handoff["epoch167_assembly_owner"],
         "different epoch 167 publisher or assembly across the private handoff")
    if "publication172" in ready:
        need(endpoints["publication172"] == handoff["protected_172_publisher"],
             "different epoch 172 publisher across the private handoff")
    record = dict(source=rev, static=frozen(STATIC), price_parent=prior, writer_parent=owner, writer_package=ready["package"],
                  fixture_price=price, fixture_writer=writer, price_members=price_members, writer_members=writer_members,
                  price=priced, writer=checked, cutover=isolated, isolated=True, production_started=False)
    return save(BASE / f"TENTH_REGISTRATION_QA_{time.time_ns()}.json", record)


def issue(mode, current, rev, proof):
    _, _, active_price, version, owner, active, ready = current
    path = Path(proof["path"])
    need(path.parent == BASE and re.fullmatch(r"TENTH_REGISTRATION_QA_[0-9]+\.json", path.name) and frozen(path) == proof,
         "wrong tenth qualification receipt")
    passed = read(proof)
    need(passed["source"] == rev and passed["isolated"] and not passed["production_started"]
         and passed["writer_parent"] == owner and passed["writer_package"] == ready["package"]
         and passed["static"] == frozen(STATIC) and passed["cutover"]["exact_cli_exit"] == 0
         and passed["cutover"]["fixture_lock_transferred"] and not passed["cutover"]["production_lock_transferred"],
         "different source, writer parent or qualified package")
    prior = passed["price_parent"]
    static, guard = static_inputs()
    if mode == "issue-price":
        if active_price != prior:
            need(active_price["path"] == passed["fixture_price"]["path"] and signature(members(active_price)) == passed["price_members"],
                 "different active price after qualification")
            return active_price
        return build("price", prior, owner, active, ready, static, rev, guard, BASE, passed["price_members"])[0]
    need(active_price["path"] == passed["fixture_price"]["path"] and signature(members(active_price)) == passed["price_members"],
         "install the qualified tenth price before the writer")
    if mode == "issue-writer":
        return build("writer", ready["package"], owner, active, ready, static, rev, guard, BASE, passed["writer_members"])[0]
    writer = frozen(Path(passed["fixture_writer"]["path"]))
    need(signature(members(writer)) == passed["writer_members"], "installed writer differs from qualified package")
    checked = writer_checks(writer, owner, version + 1, static)
    return save(BASE / f"TENTH_WRITER_HANDOFF_{time.time_ns()}.json", checked["handoff"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("parents", "qualify", "issue-price", "issue-writer", "ready"))
    parser.add_argument("--proof", nargs=2, metavar=("PATH", "SHA256"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "requires privileged receipt access")
    if args.mode == "parents":
        pv, _, price, wv, owner, _, _ = shared.current()
        return dict(price_version=pv, price=price, writer_version=wv, writer=owner)
    rev = revision()
    with LOCK.open("rb") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        if args.mode == "qualify":
            return qualify(shared.current(), rev)
        need(args.proof, "qualified package proof required")
        return issue(args.mode, shared.current(), rev, dict(zip(("path", "sha256"), args.proof, strict=True)))


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True), flush=True)
