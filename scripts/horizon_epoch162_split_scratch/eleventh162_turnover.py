"""Qualify and enroll the eleventh epoch 162 continuation under the sole fleet owner."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eleventh162_packages as packages
import eleventh162_writer as writer
from eleventh162_packages import INDEX, INTERFACE, PREVIOUS_INTERFACE, need, read
from eleventh162_packages import BASE, INVOCATION, UNIT
from checkpoint169_registration import frozen, shared
from checkpoint169_turnover import latest_fleet, member_values, sealed_values
from derive143_bootstrap_retry import read_package
from following_prepare import git, save, seal
from stage_adjacent_hourly170 import persist_members

DATA = BASE / "split-v1"


def source_revision():
    repo = HERE.parents[1]
    names = ("eleventh162_turnover.py", "qualify_eleventh162.py", "eleventh162_packages.py", "eleventh162_account.py",
             "eleventh162_writer.py", "eleventh162_scope.py", "eleventh162_operator.py", "qualify_eleventh162_indexes.py",
             "sixth162_packages.py", "eleventh162_geometry.py", "next162_physical.py", "eleventh162_source.py")
    paths = [str((HERE / name).relative_to(repo)) for name in names]
    paths.append("scripts/horizon_epoch170_checkpoint_suffix/fixture_writer_cutover.py")
    rev = git(repo, "log", "-1", "--format=%H", "HEAD", "--", *paths).decode().strip()
    git(repo, "merge-base", "--is-ancestor", rev, "origin/account-updates")
    for path in paths:
        need(git(repo, "show", rev + ":" + path) == (repo / path).read_bytes(), "unpublished eleventh source " + path)
    return rev


def writer_dest(ready, version):
    return Path(ready["package"]["path"]).parent.with_name(f"tools-cold168-retry5-failed166-v{version}-entry146")


def stage(component, current, rev, output, expected=None):
    pv, before, price, wv, owner, active, ready = current
    if component == "price":
        target = before.with_name(f"issued-price-v{pv+1}")
        files = packages.price(read_package(before, price["sha256"]), before, target, price, rev)
    else:
        before = Path(ready["package"]["path"]).parent
        target = writer_dest(ready, wv+1)
        files = writer.writer(read_package(before, ready["package"]["sha256"]), before, target, wv, owner, active, ready, rev)
    members = member_values(files)
    need(expected is None or expected == members, "eleventh " + component + " differs from qualification")
    temporary = output / (component + "-" + target.name + "-" + rev)
    entries = persist_members(temporary, files, before)
    result = seal(target, entries, temporary / "PLAN.json")
    need(sealed_values(result) == members, "different sealed eleventh " + component)
    return result


def proposal(directory, version, owner, head, package):
    info = packages.checked()
    command = [sys.executable, "-IB", str(directory / "status_cycle.py"),
               f"--check-v{version}-handoff", head["path"], head["sha256"]]
    result = json.loads(subprocess.check_output(command, timeout=180))
    need(result["package"] == package and result["old_owner"] == owner and result["fleet"] == head == latest_fleet()
         and result["eleventh162_interface"] == INTERFACE and result["eleventh162_predecessor"] == info["previous"]
         and result["eleventh162_indexes"] == INDEX and result["eleventh162_provider"] == info["provider"]
         and result["eleventh162_reader"] == frozen(directory / "eleventh162_status.py")
         and result["eleventh162_reader"]["sha256"] == info["reader"]["sha256"]
         and result["terminal_private_invocations"][read(PREVIOUS_INTERFACE)["unit"]] == INVOCATION
         and UNIT not in result["protected_private_assignments"], "different eleventh cadence handoff")
    return result


def validated(pin, rev):
    result = read(pin)
    path = Path(pin["path"])
    need(path.parent == BASE and path.name.startswith("ELEVENTH162_REGISTRATION_QA_") and pin == frozen(path)
         and result["revision"] == rev and result["interface"] == INTERFACE and result["indexes"] == INDEX
         and result["private_mounts"] and result["price_members"] and result["writer_members"]
         and all(result["checks"].values()) and result["cutover"]["fixture_lock_transferred"]
         and result["cutover"]["exact_cli_exit"] == 0 and not result["cutover"]["production_lock_transferred"]
         and not result["production_started"] and result["writer_parent"] == result["handoff"]["old_owner"]
         and result["fleet"] == result["handoff"]["fleet"], "invalid eleventh registration qualification")
    return result


def issue(mode, current, rev, proof):
    _, directory, price, wv, owner, active, ready = current
    if price == proof["price_parent"]:
        need(mode == "issue-price" and owner == proof["writer_parent"], "issue the qualified eleventh price first")
        return stage("price", current, rev, BASE, proof["price_members"])
    source = read(frozen(directory / "SOURCE.json"))
    need(source["eleventh162_interface"] == INTERFACE and source["eleventh162_revision"] == rev
         and source["prior_shared_price"] == proof["price_parent"] and sealed_values(price) == proof["price_members"],
         "different current eleventh price")
    if mode == "issue-price":
        return price
    if ready.get("eleventh162_interface") == INTERFACE:
        need(ready["old_owner"] == proof["writer_parent"] and sealed_values(ready["package"]) == proof["writer_members"],
             "another writer superseded the qualified eleventh handoff")
        return ready["package"] if mode == "issue-writer" else active["ready"]
    need(owner == proof["writer_parent"] and ready["package"] == proof["writer_parent_package"], "eleventh writer parent changed")
    if mode == "issue-writer":
        return stage("writer", current, rev, BASE, proof["writer_members"])
    destination = writer_dest(ready, wv+1)
    package = frozen(destination / "deployment-seal-receipt.json")
    need(sealed_values(package) == proof["writer_members"], "unqualified eleventh writer")
    return save(BASE / f"ELEVENTH162_V{wv+1}_HANDOFF_{time.time_ns()}.json",
                proposal(destination, wv+1, owner, latest_fleet(), package))


def dispatch(mode, current, rev):
    _, directory, price, _, owner, _, ready = current
    info = packages.checked()
    issued = read(frozen(directory / "SOURCE.json"))
    need(issued["eleventh162_interface"] == ready["eleventh162_interface"] == INTERFACE
         and issued["eleventh162_indexes"] == ready["eleventh162_indexes"] == INDEX
         and issued["eleventh162_predecessor"] == ready["eleventh162_predecessor"] == info["previous"]
         and issued["eleventh162_revision"] == rev and ready["eleventh162_reader"]["sha256"] == info["reader"]["sha256"],
         "unregistered eleventh replay")
    launcher = runpy.run_path(str(Path(info["provider"]["path"]).parent / "launch.py"))
    layout = launcher["l"]
    spec = dict(schema="horizon-private-162-eleventh-enrollment-v1", writer_active=owner, operator=info["provider"],
                capacity=frozen(directory / "eleventh162_price.py"), whole_roster=price, source_commit=rev, interface=INTERFACE,
                donor=dict(path=str(layout.DONOR), sha256=layout.DONOR_SHA), tenth_terminal=info["previous"],
                held_indexes=INDEX, guard_validation=info["guard_validation"], bootstrap=info["bootstrap"]["verified_local_custody"],
                kernel_qualification=info["kernel_qualification"])
    if os.path.lexists(layout.DATA):
        registered, registration = layout.pinned(launcher["ENROLL"])
        actor, held = layout.pinned(layout.DATA / "HELD_OWNER.json")
        iid = actor["producer_invocation_id"]
        need(registered["interface"] == INTERFACE and registered["tenth_terminal"] == info["previous"]
             and actor["producer_unit"] == UNIT, "different eleventh enrollment")
        if not (layout.DATA / "GRANT.json").exists():
            closure, pin = layout.pinned(layout.DATA / "UNRELEASED_GUARD_CLOSURE.json")
            need(closure["held"] == held and closure["no_grant"] and closure["invocation"] == iid
                 and closure["enrollment"] == registration, "incomplete eleventh gate closure")
            return dict(invocation=iid, unreleased_closure=pin)
        grant, pin = layout.pinned(layout.DATA / "GRANT.json")
        need(grant["held"] == held and grant["iid"] == iid and grant["writer"] == registration
             and layout.bound(grant["postguard"])["fits"], "foreign eleventh grant")
        return dict(invocation=iid, grant=pin)
    preview = layout.save(BASE / f"ELEVENTH162_PREVIEW_{time.time_ns()}.json", dict(spec, preview=True), 0o400)
    quote = runpy.run_path(spec["capacity"]["path"])["quote"]("prestart", None, layout.profile(36), preview)
    result = dict(price=layout.save(BASE / f"ELEVENTH162_QUOTE_{time.time_ns()}.json", quote, 0o400),
                  **{key: quote[key] for key in ("fits", "home_margin", "ram_margin", "guard_floor")})
    if quote["fits"]:
        launcher["validate_quote"](quote, "prestart", None, preview)
        if mode == "launch":
            result["enrollment"] = layout.save(launcher["ENROLL"], spec, 0o400)
            result.update(launcher["launch"]())
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("fixture", "issue-price", "issue-writer", "ready", "quote", "launch"))
    parser.add_argument("--qualification", nargs=2, metavar=("PATH", "SHA256"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "run the private eleventh registration controller")
    rev = source_revision()
    os.umask(0o077)
    with shared.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        current = shared.current()
        if args.mode == "fixture":
            from qualify_eleventh162 import qualify
            result = qualify(current, rev)
        elif args.mode in ("issue-price", "issue-writer", "ready"):
            need(args.qualification, "supply the exact eleventh qualification")
            result = issue(args.mode, current, rev, validated(dict(zip(("path","sha256"), args.qualification, strict=True)), rev))
        else:
            result = dispatch(args.mode, current, rev)
        print(json.dumps(result, sort_keys=True), flush=True)
