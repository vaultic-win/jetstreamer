"""Qualify the versioned fourth epoch 143 admission and writer in private mounts."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "horizon_epoch170_checkpoint_suffix")]
import fourth143_registration as prior
import fourth143_retry_packages as retry
from following_prepare import git, need, read, reference, save, seal
from stage_adjacent_hourly170 import frozen, persist_members, recent
from qualify_adjacent_hourly170 import overlay
from fixture_writer_cutover import exercise

MIB = 1 << 20


def source():
    repo = HERE.parents[2]
    modules = [HERE / name for name in ("fourth143_retry.py", "fourth143_retry_packages.py", "fourth143_registration.py",
                                       "fourth143_operator.py", Path(__file__).name)]
    support = HERE.parents[1] / "horizon_epoch170_checkpoint_suffix"
    modules += [support / (name + ".py") for name in ("following_prepare", "stage_adjacent_hourly170",
                "stage_next_hourly170_cadence", "qualify_adjacent_hourly170", "fixture_writer_cutover")]
    paths = [str(path.relative_to(repo)) for path in modules]
    commit = git(repo, "log", "-1", "--format=%H", "HEAD", "--", *paths).decode().strip()
    git(repo, "merge-base", "--is-ancestor", commit, "origin/account-updates")
    for name, path in zip(paths, modules, strict=True):
        need(git(repo, "show", f"{commit}:{name}") == path.read_bytes(), "unpublished retry input " + name)
    return commit


def parents():
    price_number, price_dir = recent(prior.PRICES, r"issued-price-v([1-9][0-9]*)", True)
    writer_number, active_path = recent(prior.WRITERS, r"FAILED166_CADENCE_V([1-9][0-9]*)_ACTIVE.json", False)
    price = frozen(price_dir / "deployment-seal-receipt.json")
    writer = reference(active_path)
    active = read(writer)
    ready = read(active["ready"])
    need(price_number >= 63 and writer_number >= 94 and not active["producer_mutations"]
         and ready["package"] == frozen(Path(active["new"]["program"]).with_name("deployment-seal-receipt.json"))
         and ready.get("fourth_hourly143_contract") and "fourth_hourly143_retry_operator" not in ready,
         "different current Anza parents")
    return price_number, price, writer_number, writer, active, ready


def stage(kind, owners, rev, staging, qualified=None):
    number, price, version, writer, active, ready = owners
    if kind == "price":
        parent = Path(price["path"]).parent
        target = prior.PRICES / f"issued-price-v{number + 1}"
        candidate = retry.price_members(prior.members(price), parent, target, retry.OPERATOR, rev)
    else:
        parent = Path(ready["package"]["path"]).parent
        target, candidate = retry.writer_members(prior.members(ready["package"]), writer, active, ready, version, price, retry.OPERATOR)
    signature = prior.signature(candidate)
    if qualified is not None:
        need(signature == qualified, kind + " bytes differ from the isolated qualification")
    files = persist_members(staging / kind, candidate, parent)
    deployed = seal(target, files, staging / (kind + ".json"))
    need(prior.signature(prior.members(deployed)) == signature, "sealed retry members differ")
    return deployed


def handoff(candidate, version, fleet):
    entry = Path(candidate["path"]).with_name("status_cycle.py")
    options = [sys.executable, "-IB", str(entry), f"--check-v{version}-handoff", fleet["path"], fleet["sha256"]]
    result = json.loads(subprocess.check_output(options, text=True, timeout=180))
    need(result["package"] == candidate and result["fleet"] == fleet
         and result["fourth_hourly143_retry_operator"] == retry.OPERATOR
         and result["fourth_hourly143_unreleased_predecessor"] == retry.DRAIN, "retry was not enrolled in ordinary cadence")
    return result


def book_fixture(owners):
    group = Path("/sys/fs/cgroup") / Path("/proc/self/cgroup").read_text().strip().split(":", 2)[2].lstrip("/")
    quota, period = map(int, (group / "cpu.max").read_text().split())
    need(quota * 1_000_000 == prior.CPU * period
         and int((group / "memory.max").read_text()) == prior.FIXTURE_RAM
         and int((group / "memory.swap.max").read_text()) == 0, "different qualification limits")
    price = Path(owners[1]["path"]).with_name("capacity.py")
    whole = runpy.run_path(str(price))["complete_roster"](False, active143_for_retry=True)
    need(whole["package"] == owners[1] and whole["writer"] == owners[3] and whole["fleet"] == prior.head()
         and whole["fits"] and not whole["resource_credit_bytes"], "different or unfunded shared roster")
    q172 = frozen(prior.RT / "epoch172-current-delivery-20261121-v1/committed-verifier-v1/FINAL_NATIVE_QUOTE.json")
    need(q172["sha256"] == "2d901fa27874fa1dccfb807c59f5da4204437397d0ef869d5c1314a43e751f5e",
         "different 172 verification reservation")
    verify = read(q172)["prospective"]["plan"]
    need(verify["epoch"] == 172, "foreign verifier")
    # Keep the enrolled 172 verifier's full envelope in addition to the fixture.
    # The bounded noswap mounts are charged to the fixture cgroup.
    room = dict(ram=whole["ram_margin"] - verify["ram_bytes"] - prior.FIXTURE_RAM,
                cpu=whole["third143_exit_recorder"]["remaining_donor_cpu_micros"] - verify["cpu_quota_micros"] - prior.CPU,
                home=whole["home_margin"] - verify["home_bytes"] - prior.HOME)
    need(min(room.values()) >= 0, "retry fixture does not fit " + str(room))
    return dict(fleet=whole["fleet"], price=whole["package"], writer=whole["writer"], cgroup=str(group),
                ram=prior.FIXTURE_RAM, cpu=prior.CPU, home=prior.HOME, verifier_172=q172, remaining=room)


def qualify(owners, rev):
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use a private mount namespace")
    scratch = Path("/tmp")
    limits = os.statvfs(scratch)
    mount = subprocess.check_output(["findmnt", "-n", "-T", str(scratch), "-o", "FSTYPE,OPTIONS"], text=True).strip()
    need(mount.startswith("tmpfs ") and "noswap" in mount.split(maxsplit=1)[1].split(",")
         and limits.f_blocks * limits.f_frsize <= 96 * MIB, "invalid private qualification backing")
    funding = book_fixture(owners)
    overlay(scratch, prior.PRICES)
    overlay(scratch, prior.WRITERS)
    price = stage("price", owners, rev, scratch)
    writer = stage("writer", owners, rev, scratch)
    fleet = prior.head()
    candidate = runpy.run_path(str(Path(price["path"]).with_name("capacity.py")))["complete_roster"](False, active143_for_retry=True)
    need(candidate["fleet"] == fleet == funding["fleet"] and candidate["package"] == price and candidate["writer"] == owners[3]
         and candidate["fourth_hourly_143_accounting"] == dict(phase="prepared", charged=False, owner=None)
         and "held_guard_floor_comparisons" in candidate and not candidate["resource_credit_bytes"],
         "qualification altered a replay reservation or lost the guarded roster")
    try:
        runpy.run_path(str(Path(price["path"]).with_name("capacity.py")))["fourth143_roster"]()
    except (ValueError, KeyError) as err:
        need(str(err) in ("'fourth_hourly143_retry_operator'", "live writer has not enrolled the fourth 143 retry"),
             "unexpected pre-enrollment refusal")
    else:
        raise ValueError("price accepted a writer that cannot observe the retry")
    proposed = handoff(writer, owners[2] + 1, fleet)
    api = runpy.run_path(str(Path(writer["path"]).with_name("status_cycle.py")))
    route, observed = api["fourth_hourly143"], read(fleet)
    older = observed[route.previous.PROFILE.field]
    context = SimpleNamespace(fleet=observed, fleet_ref=fleet, sample_ref=older["observer"])
    terminal = route.census(context, older)
    old = read(retry.DRAIN)
    need(terminal["phase"] == "terminal" and terminal["held_owner"] == old["owner"]
         and terminal["native_terminal"]["invocation_id"] == old["invocation"], "previous attempt lost from census")
    outcome = exercise(scratch, save(scratch / "retry-handoff.json", proposed), owners[4]["new"],
                       Path(owners[5]["package"]["path"]).parent, Path(writer["path"]).parent, prior.LOCK, fleet)
    need(outcome["exact_cli_exit"] == 0 and outcome["source_clock"] == outcome["end_clock"]
         and outcome["fixture_lock_transferred"] and not outcome["production_lock_transferred"]
         and prior.head() == fleet, "retry cutover changed its clock or native owners")
    return save(retry.ATTEMPT / ("QUALIFIED_" + str(time.time_ns()) + ".json"),
                dict(schema="horizon-143-fourth-retry-qualification-v1", source=rev, funding=funding, fleet=fleet,
                     parent_price=owners[1], parent_writer=owners[3], operator=retry.OPERATOR, drain=retry.DRAIN,
                     price_members=prior.signature(prior.members(price)), writer_members=prior.signature(prior.members(writer)),
                     only_isolated=True, ordinary_roster=True, preenrollment_refused=True, previous_attempt=terminal["held_owner"],
                     cutover=outcome, producer_started=False))


def issue(mode, owners, rev, proof_ref):
    proof = read(proof_ref)
    need(Path(proof_ref["path"]).parent == retry.ATTEMPT and proof["source"] == rev
         and proof["operator"] == retry.OPERATOR and proof["drain"] == retry.DRAIN
         and proof["parent_writer"] == owners[3] and proof["only_isolated"] and proof["preenrollment_refused"]
         and proof["cutover"]["fixture_lock_transferred"] and not proof["producer_started"],
         "different qualified replay or writer")
    stamp = retry.ATTEMPT / (mode + "-" + rev + "-" + owners[3]["sha256"][:12])
    if mode == "price":
        need(proof["parent_price"] == owners[1], "different shared price")
        return stage(mode, owners, rev, stamp, proof["price_members"])
    inherited = Path(proof["parent_price"]["path"]).parent
    need(Path(owners[1]["path"]).parent == inherited.with_name(f"issued-price-v{owners[0]}")
         and prior.signature(prior.members(owners[1])) == proof["price_members"],
         "successor price was not issued")
    pinned_owners = (owners[0] - 1, proof["parent_price"], *owners[2:])
    if mode == "writer":
        return stage(mode, pinned_owners, rev, stamp, proof["writer_members"])
    candidate = frozen(prior.WRITERS / f"tools-cold168-retry5-failed166-v{owners[2]+1}-entry146/deployment-seal-receipt.json")
    need(prior.signature(prior.members(candidate)) == proof["writer_members"], "different staged cadence writer")
    return save(retry.ATTEMPT / ("HANDOFF_" + str(time.time_ns()) + ".json"), handoff(candidate, owners[2]+1, prior.head()))


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("qualify", "price", "writer", "ready"))
    parser.add_argument("receipt", nargs="*")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "root qualification context required")
    with prior.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        rev = source()
        owner = parents()
        if args.mode == "qualify":
            need(not args.receipt, "qualification takes its own complete-roster quote")
            result = qualify(owner, rev)
        else:
            binding = dict(zip(("path", "sha256"), args.receipt, strict=True))
            result = issue(args.mode, owner, rev, binding)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
