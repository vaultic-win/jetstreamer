"""Seal the qualified epoch 147 provider or writer on the original enrollment parents."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]
from following_prepare import SEALER_SHA, git, need, read, reference, save
import qualify_enrollment as qa
import registration_provider as provider
import registration_writer as writer
from production_launch import LOCK, PROFILE_REF, GUARD_QA_REF
from production_profile import DATA
from production_quote import PRICES, WRITERS, current, quote


def validate_source(revision):
    root = HERE.parents[1]
    need(re.fullmatch("[0-9a-f]{40}", revision) and git(root, "rev-parse", "HEAD").decode().strip() == revision,
         "checkout differs from the qualified revision")
    git(root, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    paths = {Path(__file__).resolve(), *[HERE / name for name in provider.ADDED]}
    # Include the loaded derivation, qualification and sealing helpers that actually ran.
    for mod in tuple(sys.modules.values()):
        location = getattr(mod, "__file__", None)
        if location and location.endswith(".py"):
            member = Path(location).resolve()
            if member.is_relative_to(root):
                paths.add(member)
    for path in sorted(paths):
        need(git(root, "show", f"{revision}:{path.relative_to(root)}") == path.read_bytes(),
             "unpublished enrollment input " + str(path))


def candidates(receipt):
    parent, original = receipt["parent"], receipt["writer"]
    need(Path(parent["path"]).parent.parent == PRICES and Path(original["path"]).parent == WRITERS
         and receipt["guarded_profile"] == PROFILE_REF and receipt["guard_qa"] == GUARD_QA_REF
         and all(receipt.get(k) is True for k in ("incomplete_enrollment_refused", "duplicate_refused", "writer_check"))
         and receipt.get("producer_started") is False, "incomplete production qualification")
    read(PROFILE_REF)
    read(GUARD_QA_REF)
    read(receipt["fleet"])
    active = read(original)
    ready = read(active["ready"])
    old_package = ready["package"]
    destination, pfiles = provider.derive(provider.package(parent), parent, receipt["revision"])
    target, wfiles = writer.derive(provider.package(old_package), original, active, ready, receipt["revision"])
    need(receipt["provider"]["path"] == str(destination / "deployment-seal-receipt.json")
         and receipt["writer_package"]["path"] == str(target / "deployment-seal-receipt.json")
         and qa.signature(pfiles) == receipt["provider_members"]
         and qa.signature(wfiles) == receipt["writer_members"], "enrollment bytes differ from qualified packages")
    return (destination, pfiles, Path(parent["path"]).parent), (target, wfiles, Path(old_package["path"]).parent)


def sealed_package(destination, expected):
    if not destination.exists():
        return None
    seal = destination / "deployment-seal-receipt.json"
    need(destination.resolve(strict=True) == destination and seal.is_file() and seal.resolve(strict=True) == seal,
         "occupied enrollment target without original native seal " + str(destination))
    frozen(seal)
    result = reference(seal)
    document = read(result)
    need(document["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
         and document["sealer_sha256"] == SEALER_SHA
         and all(document.get(key) is False for key in ("publication_authorized", "r2_mutations",
                                                         "remote_mutations", "replay_launch_authorized")),
         "installed package lacks the native local-only seal")
    need(qa.signature(provider.package(result)) == expected, "another package occupies " + str(destination))
    return result


def classify(mode, actual, parents, qualified_price, proposed_writer, activation=None):
    """Check the parent pair on entry and again after sealing under the shared lock."""
    actual_price, actual_writer = actual
    parent, original = parents
    need(actual_price == parent or qualified_price is not None and actual_price == qualified_price,
         "newer or foreign capacity provider")
    if actual_writer != original:
        need(qualified_price is not None and actual_price == qualified_price and proposed_writer is not None
             and activation is not None and activation["old_owner"] == original
             and activation["package"] == proposed_writer and activation["production147_profile"] == PROFILE_REF,
             "newer or foreign active cadence writer")
        return "already-active"
    if mode == "issue-writer":
        need(qualified_price is not None and actual_price == qualified_price,
             "install the exact qualified provider before staging its writer")
    return "stage"


def state(mode, receipt, preparations):
    (dest, _, _), (target, _, _) = preparations
    installed = sealed_package(dest, receipt["provider_members"])
    staged = sealed_package(target, receipt["writer_members"])
    actual = current()
    activation = None
    if actual[1] != receipt["writer"] and staged is not None:
        owner = read(actual[1])
        number = writer.version(staged)
        need(Path(actual[1]["path"]) == WRITERS/f"FAILED166_CADENCE_V{number}_ACTIVE.json"
             and Path(owner["ready"]["path"]) == WRITERS/f"FAILED166_CADENCE_V{number}_READY.json",
             "unexpected activation identity")
        need(owner["old"]["program"] == str(Path(read(read(receipt["writer"])["ready"])["package"]["path"]).with_name("status_cycle.py"))
             and owner["new"]["program"] == str(target / "status_cycle.py") and owner["producer_mutations"] is False,
             "foreign writer successor")
        activation = read(owner["ready"])
    result = classify(mode, actual, (receipt["parent"], receipt["writer"]), installed, staged, activation)
    return result, installed, staged


def frozen(path):
    st = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(st.st_mode) and st.st_uid == 0
         and st.st_nlink == 1 and st.st_mode & 0o022 == 0, "untrusted qualification receipt")


def issue(mode, path, pin):
    need(os.geteuid() == 0 and __debug__ and mode in ("issue-provider", "issue-writer")
         and re.fullmatch("[0-9a-f]{64}", pin), "root issue command and pinned qualification required")
    frozen(path)
    binding = dict(path=str(path), sha256=pin)
    receipt = read(binding)
    validate_source(receipt["revision"])
    prepared = candidates(receipt)
    validate_source(receipt["revision"])
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        need(read(binding) == receipt, "qualification changed before enrollment")
        _, installed, _ = state(mode, receipt, prepared)
        if mode == "issue-provider" and installed is None:
            fresh = quote()
            need(fresh["provider"] == receipt["parent"] and fresh["writer"] == receipt["writer"]
                 and fresh["fits"] and fresh["resource_credit_bytes"] == 0,
                 "147 reservation no longer fits the current whole roster")
        stage = DATA / ("registration-" + pin)
        stage.mkdir(mode=0o700, exist_ok=True)
        st = stage.lstat()
        need(stage.resolve(strict=True) == stage and stat.S_ISDIR(st.st_mode) and st.st_uid == 0
             and stat.S_IMODE(st.st_mode) == 0o700, "untrusted enrollment staging root")
        if mode == "issue-writer":
            price, pfiles, pparent = prepared[0]
            # Revalidate the native provider's exact plan. This also resumes a lost
            # issue-provider receipt after the native sealer committed the allocation.
            need(qa.materialize(price, pfiles, stage / "issue-provider", inherited=pparent) == installed,
                 "different installed provider plan")
        destination, files, inherited = prepared[0] if mode == "issue-provider" else prepared[1]
        result = qa.materialize(destination, files, stage / mode, inherited=inherited)
        _, installed, staged = state(mode, receipt, prepared)
        need(result == (installed if mode == "issue-provider" else staged), "inconsistent enrollment after seal")
        # The private fixture's native seal includes its own paths/timestamp. The content
        # digest is shared with production; the live seal below is the durable local identity.
        return save(stage / (mode + ".json"), dict(qualification=binding, revision=receipt["revision"],
                    parent=receipt["parent"], writer=receipt["writer"], package=result,
                    members_sha256=qa.signature(files), mode=mode, producer_started=False, writer_activated=False))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("issue-provider", "issue-writer"))
    cli.add_argument("qualification", type=Path)
    cli.add_argument("qualification_sha256")
    args = cli.parse_args()
    os.umask(0o077)
    print(json.dumps(issue(args.mode, args.qualification, args.qualification_sha256), sort_keys=True), flush=True)
