"""Qualify only the disk-floor change for the enrolled staged epoch 167 publisher."""
import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from enroll167 import member, once
from qualify_current167 import (BUILDS, REPO, drained, fixture_limit, git, immutable, latest_fleet,
                               member_values, native, need, private_overlay, read, registration,
                               save, shared, stage)
from standalone_current167 import read_package

HERE = Path(__file__).resolve().parent
HELPER = HERE / "resume167_price.py"
KEY = "publication167_entry_floor"
METADATA = 16 << 20
OLD_QUALIFICATION = BUILDS / "registration-1796041860959782093/QUALIFICATION.json"
OLD_QUALIFICATION_SHA = "502db735508d381d08f5185d15980e3c1ff38ebab13828197fb3aa046d1dce5d"



def commit():
    paths = [str(path.relative_to(REPO)) for path in (Path(__file__).resolve(), HELPER)]
    head = git(REPO, "rev-parse", "HEAD").decode().strip()
    git(REPO, "merge-base", "--is-ancestor", head, "origin/account-updates")
    need(all(git(REPO, "show", f"{head}:{name}") == (REPO / name).read_bytes() for name in paths),
         "unpublished staged publication floor source")
    return head


def derive(current, config, revision):
    pv, pdir, parent, _, owner, _, ready = current
    initial = read(dict(path=str(OLD_QUALIFICATION), sha256=OLD_QUALIFICATION_SHA))
    need(initial["registration"] == config and initial["cutover"]["exact_cli_exit"] == 0
         and all(ready["publication167"].get(key) == value for key, value in config.items())
         and ready["publication167_original"]["operator"] != config["operator"],
         "current writer has lost the qualified 167 enrollment")
    files = read_package(pdir, parent["sha256"])
    previous = json.loads(files["SOURCE.json"][0])
    prior_helper, mode = files[HELPER.name]
    new_helper = HELPER.read_bytes()
    need(previous["publication167_current_reader"] == config and KEY not in previous and new_helper != prior_helper,
         "current price lacks the enrolled 167 helper or already includes its fix")
    new = pdir.with_name(f"issued-price-v{pv + 1}")
    files = {name: (body.replace(bytes(pdir), bytes(new)) if name.endswith(".py") else body, perms)
             for name, (body, perms) in files.items() if name != "SHA256SUMS"}
    old = sha256(prior_helper).hexdigest()
    exact = sha256(new_helper).hexdigest()
    capacity = files["capacity.py"][0].decode()
    member(files, "capacity.py", once(capacity, f"immutable(helper, {old!r})", f"immutable(helper, {exact!r})"))
    compile(new_helper, str(HELPER), "exec")
    files[HELPER.name] = new_helper, mode
    previous.update(revision=revision, prior_shared_price=parent)
    previous[KEY] = dict(helper_sha256=exact, prior_helper_sha256=old, writer=owner,
                         qualification=dict(path=str(OLD_QUALIFICATION), sha256=OLD_QUALIFICATION_SHA))
    member(files, "SOURCE.json", json.dumps(previous, sort_keys=True, indent=2) + "\n")
    return new, files


def qualify(current, config, revision):
    fixture_limit()
    old = drained(config)
    _, prior, parent, _, writer, _, _ = current
    destination, members = derive(current, config, revision)
    need(not destination.exists(), "a new provider already owns the next version")
    tmp = Path("/tmp")
    subprocess.run(["/usr/bin/mount", "-t", "tmpfs", "-o", "size=48M,noswap,mode=0700", "tmpfs", str(tmp)],
                   check=True, timeout=15)
    private_overlay(tmp, destination.parent)
    candidate = stage(tmp / "price", destination, prior, members)
    result = native(config, "quote", candidate["path"], candidate["sha256"], timeout=130)
    need(result.returncode == 0, result.stderr)
    quote = json.loads(result.stdout)
    roster = quote["whole_roster"]
    geometry = roster["publication167_resume_geometry"]
    model = geometry["physical"]
    active = roster["publication167_allocation"]
    need(quote["fits"] and quote["home_margin"] >= 0 and quote["ram_margin"] >= 0
         and quote["provider"] == roster["package"] == candidate and roster["writer"] == writer
         and roster["fleet"] == latest_fleet() and active["owner"] == old
         and active["operator"] == config["operator"] and active["memory_max"] == 8 << 30
         and active["cpu_micros_per_second"] == 2_000_000 and active["additional_home"] == METADATA
         and not active["additional_ram"] and not active["resource_credit_bytes"] and not active["archive_scratch_bytes"]
         and model["full_guard_caps_reserved"] and model["observed_required"] <= model["required"]
         and geometry["charged_metadata_bytes"] == 0
         and quote["minimum_free_bytes"] == model["required"] + METADATA == geometry["minimum_free_bytes"]
         and model["required"] == model["live_floor"] + sum(model["writes"].values()) + sum(r["cap"] for r in model["lanes"]),
         "native repaired quote changed publisher commitments or omitted guard caps")
    directory = BUILDS / f"floor-{time.time_ns()}"
    directory.mkdir(mode=0o700)
    return save(directory / "QUALIFICATION.json",
                dict(schema="horizon-167-entry-floor-qualification-v1", parent=parent, writer=writer,
                     revision=revision, members=member_values(members), config=config,
                     native_quote=quote, private_mount_and_network=True, production_started=False))


def issue(current, config, revision, proof):
    _, prior, parent, _, writer, _, _ = current
    destination, members = derive(current, config, revision)
    doc = read(immutable(proof))
    need(doc["schema"] == "horizon-167-entry-floor-qualification-v1"
         and doc["revision"] == revision and doc["writer"] == writer and doc["parent"] == parent
         and doc["config"] == config and doc["members"] == member_values(members)
         and doc["native_quote"]["fits"] and doc["private_mount_and_network"] and not doc["production_started"],
         "not the exact private floor qualification")
    return stage(proof.parent / "price", destination, prior, members)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("qualify", "issue"))
    parser.add_argument("acceptance", type=Path)
    parser.add_argument("--proof", type=Path)
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "run the native staged publication deployment as owner")
    os.umask(0o077)
    current = shared.current()
    config, revision = registration(args.acceptance), commit()
    if args.mode == "qualify":
        receipt = qualify(current, config, revision)
    else:
        need(args.proof and args.proof.parent.parent == BUILDS and args.proof.name == "QUALIFICATION.json"
             and args.proof.parent.name.startswith("floor-"), "use the actual isolated native quote")
        with shared.LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            need(shared.current()[:5] == current[:5], "changed shared price or cadence")
            receipt = issue(current, config, revision, args.proof)
    print(json.dumps(receipt, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
