"""Issue only the fixture-qualified epoch 167 price and writer enrollment."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))

from standalone167 import VERSION, REPO, derive, latest_fleet, member_values, need, pin, read, shared, source_revision
from following_prepare import git, save, seal
from stage_adjacent_hourly170 import persist_members

SCOPE = Path("/var/lib/jetstreamer/horizon_runtime_data/epoch167-exact-publication-v1")


def proposal(current, baseline, qualified, price_files, writer_files, revision):
    pnew, old, wnew = baseline
    _, pdir, parent, _, owner, active, ready = current
    need(qualified["price_parent"] == parent and qualified["writer_parent"] == owner
         and qualified["revision"] == revision
         and qualified["private_mount_and_network"] and not qualified["production_started"]
         and not qualified["shared_issuance"] and all(qualified["checks"].values())
         and qualified["cutover"]["fixture_lock_transferred"] and qualified["cutover"]["exact_cli_exit"] == 0
         and not qualified["cutover"]["production_lock_transferred"]
         and member_values(price_files) == qualified["price_members"]
         and member_values(writer_files) == qualified["writer_members"]
         and qualified["physical"]["fits"], "different or unfunded epoch 167 qualification")
    return pnew, old, wnew


def stage(folder, output, inherited, files):
    folder.mkdir(mode=0o700, exist_ok=True)
    return seal(output, persist_members(folder / "members", files, inherited), folder / "PLAN.json")


def issue(qualification, status_seal, status_qualification):
    from standalone167 import parent_state

    ref = pin(qualification)
    path = Path(ref["path"])
    need(path.parent == SCOPE and path.name.startswith("P72_V104_QUALIFICATION_"),
         "use the retained exact isolated qualification")
    qualified = read(ref)
    head = latest_fleet()
    current, ledger = parent_state(head)
    revision = source_revision(True)
    derived, price_files, writer_files = derive(current, ledger, revision, pin(status_seal), pin(status_qualification))
    pnew, old, wnew = proposal(current, derived, qualified, price_files, writer_files, revision)
    _, pdir, _, _, owner, _, _ = current
    scratch = SCOPE / ("issued-" + revision)
    scratch.mkdir(mode=0o700, exist_ok=True)
    writer = stage(scratch / "writer", wnew, old, writer_files)
    check = ["/usr/bin/python3", "-IB", str(wnew / "status_cycle.py"),
             f"--check-v{VERSION}-handoff", head["path"], head["sha256"]]
    ready = json.loads(subprocess.check_output(check, timeout=140))
    need(ready["fleet"] == head == latest_fleet() and ready["package"] == writer and ready["old_owner"] == owner,
         "writer enrollment no longer uses the accepted owner or observation")
    live_timer = subprocess.check_output(
        ["systemctl", "show", ready["timer"], "-p", "NextElapseUSecRealtime", "--value"], text=True).strip()
    due = int(subprocess.check_output(["date", "-u", "-d", live_timer, "+%s"], text=True))
    need(due - time.time() > 135, "wait for the current observer to finish before writer cutover")
    price = stage(scratch / "price", pnew, pdir, price_files)
    handoff = save(SCOPE / f"P72_V104_HANDOFF_{time.time_ns()}.json", ready)
    return dict(price=price, writer=writer, handoff=handoff, next_due=due)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qualification", nargs=2, required=True)
    parser.add_argument("--status-seal", nargs=2, required=True)
    parser.add_argument("--status-qualification", nargs=2, required=True)
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "run the issuer as the assigned owner")
    os.umask(0o077)
    path = Path(__file__).resolve()
    rel = str(path.relative_to(REPO))
    need(git(REPO, "show", "origin/account-updates:" + rel) == path.read_bytes(), "issuer source is not committed")
    with shared.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        result = issue(args.qualification, args.status_seal, args.status_qualification)
    print(json.dumps(result, sort_keys=True), flush=True)
