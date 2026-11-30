"""Restore both seventh-170 guard-floor projections to the shared provider."""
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
import stage_73807326 as stage
from derive_ram170_writer import once
from following_prepare import need, read, reference, save, seal
from qualify_adjacent_hourly170 import overlay, signature

shared = stage.shared
root = stage.route.ROOT
actor = dict(path=str(root / "SUCCESSOR_ACTOR.json"),
             sha256="397184362402650388da94d82561fdff4a8acffe85623e918079f9f0a2b8301f")
floor_module = "price143_floor_retry.py"
old = stage.observer.OLD
new = stage.observer.PREFIX


def deploy(parent, rev, scratch, expected=None):
    directory = Path(parent["path"]).parent
    target = directory.with_name(f"issued-price-v{int(directory.name[14:])+1}")
    source = shared.read_package(directory, parent["sha256"])
    ledger = json.loads(source["SOURCE.json"][0])
    need(ledger[new+"_interface"] == stage.SCOPE and ledger[new+"_receiver"] == stage.PACKAGE
         and reference(directory / floor_module)["sha256"] ==
         "27023a5e1a96e29b361caf047f772eace9c33a66d1b843c62de0485444175ce5",
         "unrecognized seventh registration or guard census")
    files = {n: (b.replace(bytes(directory), bytes(target)) if n.endswith(".py") else b, m)
             for n, (b, m) in source.items() if n != "SHA256SUMS"}
    body, mode = files[floor_module]
    text = once(body.decode(), f'"{old}"):', f'"{old}", "{new}"):')
    text = once(text, f'newer = native.get("{old}")', f'newer = native.get("{new}") or native.get("{old}")')
    files[floor_module] = text.encode(), mode
    ledger.update(revision=rev, prior_shared_price=parent, seventh170_floor_repair=actor)
    files["SOURCE.json"] = (json.dumps(ledger, indent=2, sort_keys=True)+"\n").encode(), 0o444
    work = scratch / f"corrected-seventh-170-{target.name}-{rev}-{parent['sha256'][:12]}"
    members = shared.persist_members(work, files, directory)
    if expected is not None:
        actual = {n: reference(p)["sha256"] for n, (p, _) in members.items()}
        need(actual == {n: v["sha256"] for n,v in expected.items()}, "qualified module bytes changed")
    return seal(target, members, work/"PLAN.json")


def held_quote():
    op = runpy.run_path(str(root/"operator-v1/bounded_successor.py"))
    q = op["q"]
    actual, pin = op["same_actor"]()
    need(actual["producer_invocation_id"] == "f74ad8cd3b1c46b19911810cdeb7ef99" and pin == actor,
         "different seventh actor")
    quoted = q.price("held")
    need(quoted["phase"] == "held" and quoted["fits"] and quoted["scope"] == stage.SCOPE
         and quoted["retained170_booking"] == actor and quoted["resource_credit_bytes"] == 0
         and quoted["home_margin"] > 80 << 20 and quoted["ram_margin"] > 384 << 20
         and op["funded_guard"](quoted,quoted["guard_floor"],quoted["guard_cap"]),
         "different or unfunded guarded owner")
    return quoted


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("qualify","issue","held"))
    cli.add_argument("previous", nargs="*")
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the private custody owner")
    os.umask(0o077)
    if args.action == "held":
        return held_quote()
    rev = shared.source_revision([Path(__file__).name,*stage.sources])
    with shared.LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        _, directory, parent, _, _, writer, _, _ = stage.state()
        need(shared.frozen(Path(actor["path"])) == actor, "actor receipt changed")
        if args.action == "qualify":
            scratch = Path("/tmp")
            group = Path("/sys/fs/cgroup") / Path("/proc/self/cgroup").read_text().strip().split(":",2)[2].lstrip("/")
            need(not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt")
                 and group.name.startswith("horizon-170-guard-floor-fixture-")
                 and [(group/n).read_text().strip() for n in ("memory.max","memory.swap.max","cpu.max")] ==
                 [str(384<<20),"0","100000 100000"] and
                 subprocess.check_output(["findmnt","-n","-o","FSTYPE","-T",scratch],text=True).strip()=="tmpfs"
                 and os.statvfs(scratch).f_blocks*os.statvfs(scratch).f_frsize<=96<<20,
                 "different fixture resources or namespace")
            overlay(scratch,directory.parent)
            package = deploy(parent,rev,scratch)
            q = json.loads(subprocess.check_output([sys.executable,"-IB",__file__,"held"],text=True))
            need(q["provider"]==package and q["writer"]==writer, "held quote used a different provider")
            return save(root/f"GUARD_FLOOR_QA_{time.time_ns()}.json",dict(parent=parent,writer=writer,
                actor=actor,package=package,revision=rev,members=signature(package),held=q,producer_mutations=False))
        path, digest = args.previous
        pin = dict(path=path,sha256=digest)
        p = Path(path)
        need(p.parent==root and p.name.startswith("GUARD_FLOOR_QA_") and shared.frozen(p)==pin, "foreign proof")
        qa = read(pin)
        need(qa["parent"]==parent and qa["writer"]==writer and qa["actor"]==actor and qa["revision"]==rev
             and qa["held"]["phase"]=="held" and not qa["producer_mutations"], "stale isolated fixture")
        return deploy(parent,rev,root,qa["members"])


if __name__ == "__main__":
    print(json.dumps(main()),flush=True)
