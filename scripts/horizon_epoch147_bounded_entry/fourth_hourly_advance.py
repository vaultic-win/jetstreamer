"""Issue the qualified epoch 147 reservation and launch its guarded replay."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fourth_hourly_enrollment as enrollment

previous = enrollment.third.previous
inputs = enrollment.inputs
need, read, reference = enrollment.need, enrollment.read, enrollment.reference
save = previous.save
LOCK = enrollment.stage.LOCK
PYTHON = ("/usr/bin/python3", "-IB")


def members_match(package, expected):
    return enrollment.signature(enrollment.provider.package(package)) == expected


def stage_member(directory, files, parent, expected, scratch):
    need(enrollment.signature(files) == expected, "production package differs from the isolated replay quote")
    seal = directory / "deployment-seal-receipt.json"
    pin = reference(seal) if seal.exists() else enrollment.materialize(directory, files, scratch, inherited=parent)
    need(members_match(pin, expected), "deployed package differs from the isolated replay quote")
    return pin


def current_fleet():
    path = max(inputs.RT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
               key=lambda item: item.stat().st_mtime_ns)
    return reference(path)


def provision(proof, scope, source, window=enrollment.FOURTH):
    inputs = window.inputs
    parent = proof["parent"]
    owner = proof["owner"]
    price, writerside = previous.price.current()
    active = read(owner)
    predecessor = read(active["ready"])["package"]
    pdir, prices = enrollment.derive_price(parent, scope, source, window)
    wdir, writers = enrollment.derive_writer(owner, scope, source, window)
    need(proof["source"] == source and proof["scope"] == scope
         and proof["private_mounts"] and proof["quote"]["fits"] and not proof["producer_started"]
         and proof["provider"]["path"] == str(pdir / "deployment-seal-receipt.json")
         and proof["writer_package"]["path"] == str(wdir / "deployment-seal-receipt.json"),
         "different epoch 147 qualification")
    directory = inputs.BASE / ("enrollment-" + str(time.time_ns()))
    directory.mkdir(mode=0o700)
    if writerside != owner:
        ready = read(read(writerside)["ready"])
        need(ready["old_owner"] == owner and ready["production147_profile"] == scope["profile"]
             and ready["package"]["path"] == proof["writer_package"]["path"]
             and price["path"] == proof["provider"]["path"]
             and members_match(price, proof["provider_members"])
             and members_match(ready["package"], proof["writer_members"]),
             "different active epoch 147 pair")
        return pdir, None, None
    need(price == parent or price["path"] == proof["provider"]["path"]
         and members_match(price, proof["provider_members"]), "incumbent provider changed")
    staged = stage_member(wdir, writers, Path(predecessor["path"]).parent,
                          proof["writer_members"], directory / "writer")
    version = enrollment.writer.version(staged)
    fleet = current_fleet()
    proposed = enrollment.json_command(*PYTHON, str(wdir / "status_cycle.py"), f"--check-v{version}-handoff",
                                        fleet["path"], fleet["sha256"])
    need(proposed["fleet"] == current_fleet() == fleet and proposed["package"] == staged
         and proposed["old_owner"] == owner and proposed["production147_profile"] == scope["profile"]
         and proposed["production147_guard_qa"] == scope["guard_qa"]
         and proposed["production147_predecessor"] == scope["predecessor"]
         and proposed["terminal_private_invocations"][inputs.UNIT] == inputs.PREDECESSOR
         and inputs.NEXT_UNIT not in proposed["protected_private_assignments"],
         "live writer handoff lost its epoch 147 scope")
    stage_member(pdir, prices, Path(parent["path"]).parent,
                 proof["provider_members"], directory / "price")
    proposal = save(directory / "HANDOFF.json", proposed)
    return pdir, wdir / f"cutover{version}.py", proposal


def qualify(window=enrollment.FOURTH):
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        args = ("/usr/bin/unshare", "--mount", "--net", "--fork", "--propagation", "private",
                *PYTHON, str(Path(enrollment.__file__).resolve()), "rehearse")
        if window is not enrollment.FOURTH:
            args += (f"--{window.inputs.NAME}",)
        lines = subprocess.check_output(args, text=True, timeout=420).splitlines()
        proof = json.loads(lines[-1])
        need(proof["quote"]["fits"] and proof["fleet"] == current_fleet(),
             "the epoch 147 replay did not fit the accepted fleet")
        prefix = window.inputs.NAME.upper().replace("-", "_")
        return save(window.inputs.BASE / f"{prefix}_ENROLLMENT_QA_{time.time_ns()}.json", proof)


def advance(proof_pin=None, window=enrollment.FOURTH):
    source = enrollment.revision(window=window)
    repo = Path(source["repository"])
    path = Path(__file__).resolve()
    need(path.read_bytes() == previous.git(repo, "show", f"{source['commit']}:{path.relative_to(repo)}"),
         "unpublished epoch 147 dispatch")
    proof_pin = proof_pin or qualify(window)
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        scope = enrollment.scope(window)
        pdir, cutover, proposal = provision(read(proof_pin), scope, source, window)
    if cutover:
        subprocess.run([*PYTHON, str(cutover), "--cutover", proposal["path"]], check=True, timeout=300)
    return enrollment.json_command(*PYTHON, str(pdir / "production_launch.py"), "launch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    hourly = parser.add_mutually_exclusive_group()
    hourly.add_argument("--fifth-hourly", action="store_const", const=enrollment.FIFTH, dest="window")
    hourly.add_argument("--sixth-hourly", action="store_const", const=enrollment.SIXTH, dest="window")
    hourly.add_argument("--seventh-hourly", action="store_const", const=enrollment.SEVENTH, dest="window")
    hourly.add_argument("--eighth-hourly", action="store_true")
    parser.add_argument("proof_path", nargs="?")
    parser.add_argument("proof_sha", nargs="?")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__ and bool(args.proof_path) == bool(args.proof_sha),
         "run as the evidence owner with an optional exact qualification path and SHA-256")
    os.umask(0o077)
    proof_pin = dict(path=args.proof_path, sha256=args.proof_sha) if args.proof_path else None
    window = enrollment.eighth_window() if args.eighth_hourly else args.window or enrollment.FOURTH
    print(json.dumps(advance(proof_pin, window), sort_keys=True), flush=True)
