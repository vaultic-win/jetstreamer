"""Issue epoch 146's qualified provider and writer packages and save a handoff."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from qualify146 import (
    LOCK, SHARED, before_cutoff, check_live, checked_proposal,
    immutable, need, prepare, publisher, read, registration, revision, route, save, stage, timer_for,
)


def issue(proof_pin):
    proof = read(proof_pin)
    source = revision(published=True)
    reg, config = registration(proof["binding"]["registration"])
    return issue_registered(proof_pin, proof, reg, config, source, epoch=146, enrollment_route=route,
                            check_publisher=publisher)


def issue_registered(proof_pin, proof, reg, config, source, *, epoch, enrollment_route, check_publisher):
    binding, price, prices, writer, writers, version, active, inherited = prepare(
        source, reg, config, epoch=epoch, enrollment_route=enrollment_route)
    schema = f"horizon-epoch{epoch}-live-enrollment-qualification-v1"
    incumbent_refusal = f"Error: active writer did not enroll this epoch {epoch} publisher"
    cutover = proof["cutover"]
    refusal = read(proof["incumbent_refusal"])
    quote = read(cutover["after_cutover"])
    qualified = read(proof["handoff"])
    need(proof["schema"] == schema and proof["binding"] == binding and read(proof["derivation"]) == binding
         and proof["fits"] is True and quote["fits"] is True
         and quote["provider"] == proof["provider"] and quote["whole_roster"]["fleet"] == binding["fleet"]
         and qualified[f"publication{epoch}"] == config and qualified["package"] == proof["writer"]
         and refusal["exit"] != 0 and refusal["error"] == incumbent_refusal
         and refusal["writer"] == binding["writer_parent"] and refusal["provider"] == proof["provider"]
         and refusal["fleet"] == binding["fleet"] and cutover["exact_cli_exit"] == 0
         and cutover["source_writer"] == active["new"] and cutover["fixture_lock_transferred"] is True
         and cutover["production_lock_transferred"] is False and proof["publisher_started"] is False
         and proof["r2_mutations"] is False, f"different or unfit isolated epoch {epoch} qualification")
    check_live(binding, active)
    need(not price.exists() and check_publisher(config, layout=True) == proof["publisher"],
         "publisher condition or issued provider changed after qualification")
    before_cutoff(timer_for(qualified, binding["fleet"]), 260)
    work = Path(tempfile.mkdtemp(prefix="issue-", dir=Path(proof_pin["path"]).parent))
    staged_writer = stage(work / "writer", writer, Path(inherited["package"]["path"]).parent, writers)
    handoff = checked_proposal(writer, version, staged_writer, binding, config, inherited, epoch=epoch)
    check_live(binding, active)
    due = before_cutoff(timer_for(handoff, binding["fleet"]), 135)
    pending = save(work / "HANDOFF.json", handoff)
    staged_price = stage(work / "provider", price, Path(binding["provider_parent"]["path"]).parent, prices)
    return save(work / "ISSUED.json", dict(qualification=proof_pin, writer=staged_writer,
                                          provider=staged_price, proposal=pending, next_due=due))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("qualification", type=Path)
    cli.add_argument("qualification_sha256")
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__
         and all(os.path.samefile(f"/proc/self/ns/{kind}", f"/proc/1/ns/{kind}") for kind in ("mnt", "net")),
         "use the production host namespaces for epoch 146 issuance")
    os.umask(0o077)
    path = args.qualification
    need(path.parent.parent == SHARED.PRIVATE
         and path.parent.name.startswith(tuple(f"anza-146-v{version}-fixture-" for version in range(7, 23)))
         and path.name == "QUALIFICATION.json", "use the exact isolated epoch 146 qualification")
    proof = immutable(path)
    need(proof["sha256"] == args.qualification_sha256, "qualification digest changed")
    with LOCK.open("rb") as booking:
        fcntl.flock(booking, fcntl.LOCK_EX | fcntl.LOCK_NB)
        result = issue(proof)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
