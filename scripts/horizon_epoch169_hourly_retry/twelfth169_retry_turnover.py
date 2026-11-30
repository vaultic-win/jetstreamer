"""Qualify and activate the separately registered epoch 169 retry."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import checkpoint169_turnover as deploy
from checkpoint169_registration import need, shared
from following_prepare import git
from twelfth169_retry_registration_inputs import Contract


def revision():
    rev = deploy.revision()
    repo = HERE.parents[1]
    for name in (
        Path(__file__).name, "twelfth169_retry_registration_inputs.py", "twelfth169_retry_price.py",
        "twelfth169_retry_writer.py", "twelfth169_retry_fixture.py", "prepare_twelfth169_retry.py",
        "verify_twelfth169_retry.py", "next169_first_progress.py", "writer169_after_73327837.py",
        "following169_fixture.py", "registered169_after_73361960.py",
    ):
        path = HERE / name
        need(git(repo, "show", f"{rev}:{path.relative_to(repo)}") == path.read_bytes(), "unpublished retry source " + name)
    return rev


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("fixture", "issue-price", "issue-writer", "ready", "quote", "launch"))
    parser.add_argument("interface_sha256")
    parser.add_argument("indexes_sha256")
    parser.add_argument("--qualification", nargs=2, metavar=("PATH", "SHA256"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint operator")
    os.umask(0o077)
    rev = revision()
    with shared.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        current, head = shared.current(), deploy.latest_fleet()
        contract = Contract(args.interface_sha256, args.indexes_sha256, current, head)
        need(shared.current() == current and deploy.latest_fleet() == head, "retry registration parents changed")
        if args.mode == "fixture":
            from twelfth169_retry_fixture import run
            result = run(contract, current, rev)
        elif args.mode in ("issue-price", "issue-writer", "ready"):
            need(args.qualification, "supply the exact completed private retry fixture")
            qualification = dict(zip(("path", "sha256"), args.qualification, strict=True))
            result = deploy.issue(args.mode, contract, current, rev, deploy.check_proof(qualification, contract, rev))
        else:
            result = deploy.dispatch(args.mode, contract, current, rev)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
