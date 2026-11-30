"""Bind the tested epoch 170 reader controller to the interval ending at 73,814,094."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hourly_73807326_reader_build as reader
import hourly_73800728_reader_build as previous
from closed_successor import persist
from following_prepare import git, need, read, reference, save, seal

PREVIOUS_SOURCE = Path("/home/sol/.jetstreamer-private/epoch170-after-73807326-20261130-v1/source-reader")
CONTROL = previous.ROOT / "reader-control-v1/custody.py"
CONTROL_SHA = "1526ed87b8684b214eb645c478adee8b3cc37199eae65573f48b5cdd450e7891"
RETURN = previous.ROOT / "HOURLY_GUARD_DRAIN.json"
RETURN_SHA = "a64342dbf44701c2b8acc39fd558fe98fad18f80775c6256b724383537cab75a"


def replace(source, old, new, count=1):
    need(source.count(old) == count, "different preceding 170 reader field " + old)
    return source.replace(old, new)


def native_controls():
    need(reference(CONTROL)["sha256"] == CONTROL_SHA and reference(RETURN)["sha256"] == RETURN_SHA,
         "different prior reader or sublease return")
    bind = reader.bindings()
    old = previous.bindings()
    drain = read(reference(RETURN))
    need(drain["bindings"] == old and drain["producer_drained"] and drain["guard_drained"] and drain["scratch_released"]
         and drain["classifier_sublease_returned"] and not drain["resource_credit_bytes"],
         "prior native reader subleases have not returned")
    prior_scope = read(reader.SCOPE)
    closure = read(prior_scope["predecessor"])
    need(closure["drain"] == reference(RETURN) and closure["custody"] == drain["custody"] and
         prior_scope["previous_interface"] == old["scope"] and closure["closed_comparison"] == prior_scope["retained_comparison"],
         "different registered predecessor")
    source = CONTROL.read_text()
    source = replace(source, f"REPO = Path({str(PREVIOUS_SOURCE)!r})", f"REPO = Path({str(HERE.parents[1])!r})")
    source = replace(source, "hourly_73800728_reader_build", "hourly_73807326_reader_build", 2)
    source = replace(source, str(previous.ROOT.parent/"epoch170-from-73794079-ram-20261128-v1/retry-v5/HOURLY_GUARD_DRAIN.json"), str(RETURN))
    source = replace(source, "e5f0f9f048f2dd108af2b719c142d360b085b72bc1daa7a009d7a81c6d50c3cd", RETURN_SHA)
    source = replace(source, "6003d71634fd418c9ac2119f13391ec3", previous.IID)
    source = replace(source, "hourly170_from_73800728_accounting", "hourly170_from_73807326_accounting", 2)
    compile(source, "custody.py", "exec")
    return bind, source.encode()


def source_revision():
    repo = HERE.parents[1]
    rev = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", rev, "origin/account-updates")
    for name in (Path(__file__), Path(reader.__file__), HERE/"hourly_73807326_checkpoints.rs"):
        file = name.resolve()
        need(git(repo, "show", rev+":"+str(file.relative_to(repo))) == file.read_bytes(), "unpublished source "+file.name)
    return rev


def stage():
    revision = source_revision()
    bind, source = native_controls()
    folder = reader.ROOT / "reader-control-source-v1"
    folder.mkdir(mode=0o700, exist_ok=True)
    target = folder / "custody.py"
    persist(target, source)
    pkg = seal(reader.ROOT/"reader-control-v1", {target.name:(target,0o444)}, folder/"SEAL_PLAN.json")
    return save(reader.ROOT/"READER_CONTROL_HANDOFF.json", dict(revision=revision, bindings=bind, package=pkg,
                       preceding_controller=reference(CONTROL), preceding_return=reference(RETURN)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("check","seal"))
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "run the private reader preparer")
    os.umask(0o077)
    print(json.dumps(native_controls()[0] if args.mode == "check" else stage(), sort_keys=True))
