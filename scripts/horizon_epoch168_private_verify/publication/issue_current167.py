"""Seal, qualify, or issue the staged epoch 167 publication registration."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from qualify_current167 import (BUILDS, derive, drained, immutable, latest_fleet, member_values, need,
                               operator_seal, proposal, qualify, read, registration, save, shared, stage)
from standalone167 import HERE, REPO
from following_prepare import git

TRACKED = ("adopt_current167.py", "enroll_current167.py", "standalone_current167.py",
           "transition_current167.py", "qualify_current167.py", "issue_current167.py", "resume167_price.py")


def source_revision():
    head = git(REPO, "rev-parse", "HEAD").decode().strip()
    git(REPO, "merge-base", "--is-ancestor", head, "origin/account-updates")
    for name in TRACKED:
        path = HERE / name
        need(git(REPO, "show", head + ":" + str(path.relative_to(REPO))) == path.read_bytes(),
             "unpublished epoch 167 registration: " + name)
    return head


def issue(ref, revision, config):
    proof = read(ref)
    current = shared.current()
    _, pdir, prior_price, version, owner, _, prior_ready = current
    head = latest_fleet()
    (pnew, old, wnew), prices, writers = derive(current, revision, config)
    cutover = proof["cutover"]
    need(proof["schema"] == "horizon-current-reader-167-registration-qualification-v1"
         and proof["revision"] == revision and proof["registration"] == config
         and proof["original_failed"] == drained(config)
         and proof["price_parent"] == prior_price and proof["writer_parent"] == owner
         and proof["price_members"] == member_values(prices) and proof["writer_members"] == member_values(writers)
         and proof["fitted_existing_slot"] and proof["old_writer_quote_refused"]
         and cutover["exact_cli_exit"] == 0 and cutover["fixture_lock_transferred"]
         and not cutover["production_lock_transferred"] and not proof["production_started"] and not proof["r2_mutations"],
         "different exact registration qualification or shared parent")
    work = Path(ref["path"]).parent
    writer = stage(work / "writer", wnew, old, writers)
    ready = proposal(wnew, version+1, head)
    need(ready["package"] == writer and ready["old_owner"] == owner and ready["fleet"] == head == latest_fleet()
         and ready["publication167_original"] == prior_ready["publication167"]
         and all(ready["publication167"][key] == value for key, value in config.items()),
         "epoch 167 writer proposal changed its source or accepted fleet")
    current_due = subprocess.check_output(["/usr/bin/systemctl", "show", ready["timer"],
                                          "-p", "NextElapseUSecRealtime", "--value"], text=True).strip()
    due = int(subprocess.check_output(["/usr/bin/date", "-u", "-d", current_due, "+%s"], text=True))
    need(due - time.time() > 135, "let the existing observer finish before writer cutover")
    price = stage(work / "price", pnew, pdir, prices)
    handoff = save(work / f"HANDOFF-{time.time_ns()}.json", ready)
    return save(work / f"ISSUED-{time.time_ns()}.json",
                dict(writer=writer, price=price, proposal=handoff, qualification=ref, next_due=due))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal-operator", "qualify", "issue"))
    cli.add_argument("evidence", type=Path)
    cli.add_argument("--acceptance", type=Path)
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "run the bound registration as root")
    os.umask(0o077)
    rev = source_revision()
    with shared.LOCK.open("rb") as lock:
        if args.action != "qualify":
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.action == "seal-operator":
            result = operator_seal(args.evidence)
        elif args.action == "qualify":
            config = registration(args.evidence)
            checked = qualify(shared.current(), rev, config)
            directory = BUILDS / f"registration-{time.time_ns()}"
            directory.mkdir(mode=0o700)
            result = save(directory / "QUALIFICATION.json", checked)
        else:
            path = args.evidence
            need(args.acceptance and path.parent.parent == BUILDS and path.parent.name.startswith("registration-")
                 and path.name == "QUALIFICATION.json", "use the actual isolated registration qualification")
            result = issue(immutable(path), rev, registration(args.acceptance))
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
