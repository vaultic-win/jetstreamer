"""Repair thirteenth compiler accounting on the enrolled provider."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import thirteenth143_provider as enrollment

prior, shared = enrollment.prior, enrollment.shared
need, read, reference, save = enrollment.need, enrollment.read, enrollment.reference, enrollment.save
BASE = enrollment.BASE
SCHEMA = "horizon-thirteenth143-compiler-order-repair-v1"


def derive(parent, revision):
    source = prior.members(parent)
    folder = Path(parent["path"]).parent
    target = folder.with_name(f"issued-price-v{int(folder.name.removeprefix('issued-price-v')) + 1}")
    capacity, mode = source["capacity.py"]
    fixed = enrollment.one(capacity.decode(), enrollment.COMPILER_ACCOUNT, "")
    source["capacity.py"] = enrollment.account_after_twelfth(fixed).encode(), mode
    files = {name: (body.replace(bytes(folder), bytes(target)) if name.endswith(".py") else body, mode)
             for name, (body, mode) in source.items() if name != "SHA256SUMS"}
    ledger = json.loads(files["SOURCE.json"][0])
    need("thirteenth143_compiler_registration" in ledger and "thirteenth143_compiler_order_repair" not in ledger,
         "expected a single unresolved thirteenth compiler enrollment")
    ledger.update(revision=revision, prior_shared_price=parent, thirteenth143_compiler_order_repair=True)
    files["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    compile(files["capacity.py"][0], "capacity.py", "exec")
    return target, files


def deploy(parent, revision, stage, expected=None):
    target, files = derive(parent, revision)
    signature = prior.signature(files)
    need(expected is None or signature == expected, "compiler repair differs from isolated qualification")
    members = prior.persist_members(stage, files, Path(parent["path"]).parent)
    package = shared.seal(target, members, stage / "PLAN.json")
    need(prior.signature(prior.members(package)) == signature, "different installed provider members")
    return package, signature


def verify_roster(package, writer):
    capacity = Path(package["path"]).with_name("capacity.py")
    census = capacity.with_name("thirteenth143_compiler_census.py")
    roster = runpy.run_path(str(capacity))["complete_roster"](False, active143_for_retry=True)
    compiler = roster["thirteenth143_compiler_accounting"]
    replay = roster["twelfth_hourly_143_accounting"]
    need(roster["package"] == package and roster["writer"] == writer and roster["fleet"] == prior.head()
         and compiler["active"] and compiler["owner"] == runpy.run_path(str(census))["current"]()
         and replay["phase"] == "drained" and not replay["charged"]
         and replay["owner"]["iid"] == enrollment.intake.READER.invocation
         and not roster["resource_credit_bytes"], "the active compiler, drained replay or writer changed")
    return dict(fleet=roster["fleet"], compiler=compiler, preceding=replay["owner"]["iid"])


def qualify(parent, writer, revision):
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "private mount namespace required")
    scratch = Path("/tmp")
    subprocess.run(["mount", "--make-rprivate", "/"], check=True)
    subprocess.run(["mount", "-t", "tmpfs", "-o", "size=96M,noswap,nodev,nosuid,mode=0700", "tmpfs", str(scratch)],
                   check=True)
    prior.overlay(scratch, Path(parent["path"]).parent.parent)
    package, signature = deploy(parent, revision, scratch / "compiler-order")
    proof = verify_roster(package, writer)
    return save(BASE / ("THIRTEENTH_COMPILER_ORDER_QA_" + parent["sha256"][:14] + ".json"),
                dict(schema=SCHEMA, revision=revision, parent=parent, writer=writer, signature=signature, **proof))


def issue(parent, writer, revision, path, digest):
    pin = dict(path=str(path), sha256=digest)
    need(path.parent == BASE and prior.frozen(path) == pin, "different compiler roster repair receipt")
    proof = read(pin)
    need(proof["schema"] == SCHEMA and proof["revision"] == revision and proof["parent"] == parent
         and proof["writer"] == writer and proof["fleet"] == prior.head() and proof["compiler"]["active"],
         "compiler repair qualification no longer matches its live parents and sample")
    census = Path(parent["path"]).with_name("thirteenth143_compiler_census.py")
    need(proof["compiler"]["owner"] == runpy.run_path(str(census))["current"](),
         "compiler changed after roster qualification")
    package, _ = deploy(parent, revision, BASE / ("compiler-order-" + digest[:14]), proof["signature"])
    return dict(package=package, qualified=pin, readback=verify_roster(package, writer))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("qualify", "issue"))
    cli.add_argument("proof", nargs="*")
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "run as the bound compiler receipt owner")
    os.umask(0o077)
    enrollment.intake.previous.published_source(__file__, enrollment.__file__)
    revision = enrollment.verified_revision()
    with prior.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        _, _, parent, _, writer, _, _ = prior.shared.current()
        if args.mode == "qualify":
            result = qualify(parent, writer, revision)
        else:
            path, digest = args.proof
            result = issue(parent, writer, revision, Path(path), digest)
    print(json.dumps(result, sort_keys=True), flush=True)
