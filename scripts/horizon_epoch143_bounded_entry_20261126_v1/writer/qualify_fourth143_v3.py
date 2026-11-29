"""Qualify and issue the native epoch 143 retry in the existing Anza scheduler."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fourth143_v3 as route
import fourth143_v3_packages as packages
import fourth143_registration as shared
from fixture_writer_cutover import exercise
from following_prepare import git, need, read, reference, save, seal
from qualify_adjacent_hourly170 import overlay
from qualify_fourth143_retry import book_fixture
from stage_adjacent_hourly170 import frozen, persist_members, recent


def source():
    paths = [str((route.HERE / name).relative_to(route.REPO)) for name in
             (Path(__file__).name, "fourth143_v3_packages.py", "fourth143_v3.py")]
    commit = git(route.REPO, "log", "-1", "--format=%H", "--", *paths).decode().strip()
    git(route.REPO, "merge-base", "--is-ancestor", commit, "origin/account-updates")
    for name in paths:
        need(git(route.REPO, "show", f"{commit}:{name}") == (route.REPO / name).read_bytes(),
             "unpublished fourth 143 scheduler source " + name)
    return commit


def parents():
    price_number, price_dir = recent(shared.PRICES, r"issued-price-v([1-9][0-9]*)", True)
    writer_number, active_path = recent(shared.WRITERS, r"FAILED166_CADENCE_V([1-9][0-9]*)_ACTIVE.json", False)
    price = frozen(price_dir / "deployment-seal-receipt.json")
    writer = reference(active_path)
    active = read(writer)
    ready = read(active["ready"])
    program = Path(active["new"]["program"])
    need(price_number >= 66 and writer_number >= 97 and not active["producer_mutations"]
         and ready["package"] == frozen(program.with_name("deployment-seal-receipt.json"))
         and program.parent == shared.WRITERS / f"tools-cold168-retry5-failed166-v{writer_number}-entry146"
         and ready["fourth_hourly143_retry_operator"] == route.PREVIOUS and ready["sixth162_interface"]
         and "fourth_hourly143_v3_contract" not in ready, "different current Anza scheduler")
    return price_number, price, writer_number, writer, active, ready


def stage(kind, owners, commit, deployed, directory, expected=None):
    price_number, price, version, writer, active, ready = owners
    if kind == "price":
        parent = Path(price["path"]).parent
        target = shared.PRICES / f"issued-price-v{price_number + 1}"
        files = packages.price_members(shared.members(price), parent, target, deployed, commit)
    else:
        parent = Path(ready["package"]["path"]).parent
        target, files = packages.writer_members(shared.members(ready["package"]), writer, active,
                                                ready, version, price, deployed)
    signature = shared.signature(files)
    need(expected is None or signature == expected, "retry bytes differ from isolated " + kind + " qualification")
    directory.mkdir(mode=0o700, exist_ok=True)
    inputs = persist_members(directory / kind, files, parent)
    candidate = seal(target, inputs, directory / (kind + ".json"))
    need(shared.signature(shared.members(candidate)) == signature, "sealed members differ from staged " + kind)
    return candidate


def proposal(candidate, version, fleet, deployed):
    program = Path(candidate["path"]).with_name("status_cycle.py")
    args = [sys.executable, "-IB", str(program), f"--check-v{version}-handoff", fleet["path"], fleet["sha256"]]
    row = json.loads(subprocess.check_output(args, text=True, timeout=180))
    need(row["package"] == candidate and row["fleet"] == fleet and row["sixth162_interface"]
         and row["fourth_hourly143_v3_operator"] == deployed["operator"]
         and row["fourth_hourly143_v3_contract"] == deployed["contract"]
         and row["fourth_hourly143_v3_drain"] == route.V2_DRAIN, "retry absent from ordinary cadence")
    return row


def qualify(owners, commit, deployed):
    scratch = Path("/tmp")
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use an isolated mount namespace")
    mtype, flags = subprocess.check_output(["findmnt","-n","-T",str(scratch),"-o","FSTYPE,OPTIONS"], text=True).split()
    size = os.statvfs(scratch)
    need(mtype == "tmpfs" and "noswap" in flags.split(",")
         and size.f_blocks * size.f_frsize <= shared.TMPFS, "unbounded qualification scratch")
    funding = book_fixture(owners)
    overlay(scratch, shared.PRICES)
    overlay(scratch, shared.WRITERS)
    price = stage("price", owners, commit, deployed, scratch)
    writer = stage("writer", owners, commit, deployed, scratch)
    fleet = shared.head()
    tool = runpy.run_path(str(Path(price["path"]).with_name("capacity.py")))
    quote = tool["complete_roster"](False, active143_for_retry=True)
    need(quote["fleet"] == fleet == funding["fleet"] and quote["package"] == price and quote["writer"] == owners[3]
         and quote["fourth_hourly_143_accounting"] == dict(phase="prepared", charged=False, owner=None)
         and quote["sixth_162_accounting"] and "held_guard_floor_comparisons" in quote
         and not quote["resource_credit_bytes"], "retry altered a sibling booking or used another roster")
    try:
        tool["fourth143_roster"]()
    except (ValueError, KeyError) as error:
        need(str(error) in ("'fourth_hourly143_v3_operator'", "live writer has not enrolled the fourth 143 retry"),
             "wrong refusal before writer enrollment")
    else:
        raise ValueError("retry priced without its enrolled writer")
    proposed = proposal(writer, owners[2] + 1, fleet, deployed)
    previous = read(route.DRAIN)
    need(proposed["terminal_private_invocations"][route.OLD_UNIT] == previous["invocation"]
         and route.UNIT not in proposed["protected_private_assignments"],
         "retry lost a closed predecessor or activated the native unit")
    outcome = exercise(scratch, save(scratch / "retry-v3-handoff.json", proposed), owners[4]["new"],
                       Path(owners[5]["package"]["path"]).parent, Path(writer["path"]).parent, route.LOCK, fleet)
    need(outcome["exact_cli_exit"] == 0 and outcome["fixture_lock_transferred"]
         and not outcome["production_lock_transferred"] and outcome["source_clock"] == outcome["end_clock"]
         and shared.head() == fleet, "retry changed incumbent writers or cadence")
    return save(route.ATTEMPT / f"QUALIFIED_{time.time_ns()}.json", dict(
        source=commit, deployment=deployed, funding=funding, fleet=fleet, price_parent=owners[1],
        writer_parent=owners[3], registered_sixth=proposed["sixth162_interface"],
        price_members=shared.signature(shared.members(price)), writer_members=shared.signature(shared.members(writer)),
        cutover=outcome, price_before_writer_refused=True, private_mounts=True, producer_started=False))


def issue(mode, owners, commit, deployed, proof_ref):
    path = Path(proof_ref["path"])
    need(path.parent == route.ATTEMPT and path.name.startswith("QUALIFIED_") and frozen(path) == proof_ref,
         "foreign qualification file")
    proof = read(proof_ref)
    need(proof["source"] == commit and proof["deployment"] == deployed and proof["writer_parent"] == owners[3]
         and proof["registered_sixth"] == owners[5]["sixth162_interface"] and proof["private_mounts"]
         and proof["price_before_writer_refused"] and proof["cutover"]["fixture_lock_transferred"]
         and not proof["cutover"]["production_lock_transferred"] and not proof["producer_started"],
         "different guarded retry or writer")
    stamp = route.ATTEMPT / (mode + "-" + commit + "-" + owners[3]["sha256"][:12])
    if mode == "issue-price":
        need(proof["price_parent"] == owners[1], "different current price")
        return stage("price", owners, commit, deployed, stamp, proof["price_members"])
    prior = Path(proof["price_parent"]["path"]).parent
    need(prior.with_name(f"issued-price-v{owners[0]}") == Path(owners[1]["path"]).parent
         and int(prior.name.rsplit("v", 1)[1])+1 == owners[0]
         and shared.signature(shared.members(owners[1])) == proof["price_members"],
         "qualified price has not been issued")
    if mode == "issue-writer":
        inherited = (owners[0] - 1, proof["price_parent"], *owners[2:])
        return stage("writer", inherited, commit, deployed, stamp, proof["writer_members"])
    version = owners[2] + 1
    candidate = frozen(shared.WRITERS / f"tools-cold168-retry5-failed166-v{version}-entry146/deployment-seal-receipt.json")
    need(shared.signature(shared.members(candidate)) == proof["writer_members"], "different staged retry writer")
    return save(route.ATTEMPT / f"HANDOFF_V{version}_{time.time_ns()}.json",
                proposal(candidate, version, shared.head(), deployed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("qualify", "issue-price", "issue-writer", "ready"))
    parser.add_argument("--qualification", nargs=2, metavar=("PATH", "SHA256"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the root retry scheduler")
    os.umask(0o077)
    with route.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        owners, commit, deployed = parents(), source(), route.deployment()
        if args.mode == "qualify":
            need(args.qualification is None, "qualification uses its fresh census")
            result = qualify(owners, commit, deployed)
        else:
            need(args.qualification is not None, "supply the exact isolated qualification")
            ref = dict(zip(("path", "sha256"), args.qualification, strict=True))
            result = issue(args.mode, owners, commit, deployed, ref)
    print(json.dumps(result), flush=True)
