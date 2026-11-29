"""Derive the standalone 167 overlays from the registered P70/V101 pair."""

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
REPO = SCRIPTS.parent
sys.path.insert(0, str(HERE))
sys.path[:0] = [str(SCRIPTS / name) for name in (
    "horizon_epoch162_split_scratch", "horizon_epoch169_hourly_retry",
    "horizon_epoch170_checkpoint_suffix", "horizon_epoch143_bounded_entry_20261126_v1/writer",
)]

import enroll167 as overlay
from checkpoint169_registration import frozen, json_bytes, need, read, shared
from checkpoint169_turnover import latest_fleet, member_values
from derive143_bootstrap_retry import read_package
from following_prepare import git
from stage_next_hourly170_cadence import lift

PRICE = "00c6497ba6fecddde1fe540e13ffa3dd8832078dd893431c10346ed57eed1d38"
WRITER = "d4be26b079bb12432431396ee49655ede79f5fa9fc7e444178dea28d697b805e"
OWNER = "71fc82bf1604a8c60ce61b1347c87996f483b4c66027af8208c2be6ddd2690df"
READY = "69fb993683d2cce4ae5eb809205f3f2fc8fb37fd2cae957f0eb6e0e818c81447"
SOURCE = "6e2621e0bd7c35b4d32b75021140bdd9fcc92e24"
SIBLINGS = (
    "seventh162_interface", "seventh162_indexes", "seventh162_predecessor",
    "checkpoint169_73279774_interface", "checkpoint169_73279774_held_index_access",
    "checkpoint169_73279774_predecessor", "checkpoint169_73279774_provider",
    "hourly170_from_73794079_interface", "fourth162_interface",
)
VERSION = 102
FAKE_STATUS = dict(path="/source-only/epoch167-status-seal.json", sha256="0"*64)
FAKE_QUALIFICATION = dict(path="/source-only/epoch167-status-qualification.json", sha256="1"*64)


def source_revision(published):
    tracked = tuple(HERE / name for name in (
        "standalone167.py", "fixture167.py", "transition167_v102.py", "enroll167.py", "cadence167.py"))
    paths = [str(path.relative_to(REPO)) for path in tracked]
    revision = git(REPO, "log", "-1", "--format=%H", "HEAD", "--", *paths).decode().strip()
    need(re.fullmatch("[0-9a-f]{40}", revision), "unbound standalone 167 source")
    git(REPO, "merge-base", "--is-ancestor", SOURCE, revision)
    if published:
        git(REPO, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for path, relative in zip(tracked, paths, strict=True):
        need(git(REPO, "show", revision + ":" + relative) == path.read_bytes(),
             "different committed standalone source " + relative)
    return revision


def parent_state(head):
    current = shared.current()
    pv, pdir, price, wv, owner, active, ready = current
    package = ready["package"]
    need((pv, wv, price["sha256"], package["sha256"], owner["sha256"], active["ready"]["sha256"])
         == (70, 101, PRICE, WRITER, OWNER, READY),
         "different current standalone 167 parent; rederive against the actual paired source")
    old = Path(package["path"]).parent
    need(old == Path(active["new"]["program"]).parent and frozen(old/"deployment-seal-receipt.json") == package
         and frozen(Path(active["ready"]["path"])) == active["ready"]
         and not active["producer_mutations"] and head == latest_fleet(),
         "changed active writer or accepted fleet")
    ledger = read(frozen(pdir/"SOURCE.json"))
    need(ledger["revision"] == SOURCE and "publication167" not in ledger and "publication167" not in ready
         and all(ledger[field] == ready[field] == frozen(Path(ready[field]["path"])) for field in SIBLINGS)
         and all(ledger["fourth_hourly143_v4"][f] == ready["fourth_hourly143_v4_" + f]
                 for f in ("contract", "drain", "operator"))
         and ledger["private_scan_167"] and ledger["publication168_admission"] == ready["publication168"]["operator"],
         "standalone 167 parent lost a producer or closed delivery")
    fleet = read(head)
    need(fleet["owner"] == "/root" and len(fleet["epochs"]) == 100
         and not any(row["epoch"] == 167 for row in (
             fleet["actual_executing_replays"] + fleet["actual_active_private_diagnostics"]
             + fleet["actual_active_bootstraps"])),
         "another epoch 167 replay or private producer occupies the fleet")
    return current, ledger


def derive(current, ledger, revision, status_seal, status_qualification):
    _, pdir, prior_price, _, owner, active, ready = current
    old = Path(ready["package"]["path"]).parent
    pnew = pdir.with_name("issued-price-v71")
    wnew = old.with_name("tools-cold168-retry5-failed166-v102-entry146")
    inherited_price = read_package(pdir, prior_price["sha256"])
    inherited_writer = read_package(old, ready["package"]["sha256"])
    price = {name: (body.replace(bytes(pdir), bytes(pnew)) if name.endswith(".py") else body, mode)
             for name, (body, mode) in inherited_price.items() if name != "SHA256SUMS"}
    price["SOURCE.json"] = json_bytes(ledger | dict(revision=revision, prior_shared_price=prior_price)), 0o444
    price = overlay.price(price, revision)

    writer = {name: result for name, result in inherited_writer.items() if name != "SHA256SUMS"}
    overlay.member(writer, "status_cycle.py", lift(writer["status_cycle.py"][0].decode(), 101, VERSION))
    transition = (HERE/"transition167_v102.py").read_text()
    for key, value in (("V101_OWNER", owner), ("V101_PACKAGE", ready["package"]), ("V101_READY", active["ready"])):
        transition = overlay.once(transition, key + " = None", key + " = " + repr(value))
    overlay.member(writer, "transition_v102.py", transition)

    cutover = re.sub(r"(cutover|[vV])(100|101)(?!\d)", lambda m: m[1]+str(int(m[2])+1),
                     writer["cutover101.py"][0].decode())
    prior_package = read(read(ready["old_owner"])["ready"])["package"]
    cutover = overlay.once(cutover, prior_package["sha256"], ready["package"]["sha256"])
    cutover = overlay.once(cutover, ready["old_owner"]["sha256"], owner["sha256"])
    overlay.member(writer, "cutover102.py", cutover)
    for name, count in (("full170_status.py", 1), ("cold170_status.py", 5), ("joint168_status.py", 3)):
        body = inherited_writer[name][0].decode()
        anchor = repr(old.name) + ")"
        need(body.count(anchor) == count, "different existing package allowlist " + name)
        overlay.member(writer, name, body.replace(anchor, repr(old.name) + ", " + repr(wnew.name) + ")"))
    writer["SOURCE.json"] = json_bytes(dict(source_commit=revision, preceding_writer=owner,
                                            preceding_package=ready["package"],
                                            preserved_price=prior_price, preserved_source=SOURCE)), 0o444
    writer = overlay.writer(writer, VERSION, revision, status_seal, status_qualification)
    for name, result in inherited_writer.items():
        if name not in ("SHA256SUMS", "SOURCE.json", "status_cycle.py", "full170_status.py",
                        "cold170_status.py", "joint168_status.py"):
            need(writer[name] == result, "changed a retained writer member " + name)
    for name, (body, mode) in inherited_price.items():
        if name not in ("SHA256SUMS", "SOURCE.json", "capacity.py"):
            expected = body.replace(bytes(pdir), bytes(pnew)) if name.endswith(".py") else body
            need(price[name] == (expected, mode), "changed a retained price member " + name)
    return (pnew, old, wnew), price, writer


def manifest(files):
    for name, (raw, _) in files.items():
        if name.endswith(".py"):
            compile(raw, name, "exec")
    members = member_values(files)
    return dict(count=len(members), sha256=sha256(json_bytes(members)).hexdigest())


def source_check(current, ledger, revision, *status):
    result = derive(current, ledger, revision, *status)
    need(result == derive(current, ledger, revision, *status), "different standalone derivations")
    paths, price, writer = result
    tree = ast.parse(writer["transition_v102.py"][0])
    exports = {node.targets[0].id for node in tree.body if isinstance(node, ast.Assign)}
    need({"V101_SHA", "V101_SEAL", "native_assignments", "assembly"} <= exports
         and b"native_assignments = prior.native_assignments" in writer["transition_v102.py"][0]
         and b"transition_v102.native_assignments(fleet)" in writer["cutover102.py"][0]
         and b"--check-v102-handoff" in writer["cutover102.py"][0],
         "generated handoff does not use original protected roster at V102")
    return dict(price=dict(path=str(paths[0]), **manifest(price)), writer=dict(path=str(paths[2]), **manifest(writer)),
                deterministic=True, fixture_cleanup_pins=status == (FAKE_STATUS, FAKE_QUALIFICATION))


def pin(values):
    obj = dict(zip(("path", "sha256"), values, strict=True))
    need(obj == frozen(Path(obj["path"])), "different sealed 167 cleanup input")
    return obj


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("source-check", "fixture"))
    parser.add_argument("--fleet", required=True, nargs=2, metavar=("PATH", "SHA256"))
    parser.add_argument("--status-seal", nargs=2, metavar=("PATH", "SHA256"))
    parser.add_argument("--status-qualification", nargs=2, metavar=("PATH", "SHA256"))
    args = parser.parse_args()
    need(bool(args.status_seal) == bool(args.status_qualification), "use both exact cleanup artifact pins")
    need(args.mode == "source-check" or args.status_seal, "runtime fixture requires a separately qualified status tool")
    status = (pin(args.status_seal), pin(args.status_qualification)) if args.status_seal else (FAKE_STATUS, FAKE_QUALIFICATION)
    head = dict(zip(("path", "sha256"), args.fleet, strict=True))
    fleet_path = Path(head["path"])
    metadata = fleet_path.lstat()
    need(fleet_path.resolve(strict=True) == fleet_path and fleet_path.is_file()
         and metadata.st_uid == 0 and metadata.st_nlink == 1 and not metadata.st_mode & 0o022,
         "different root-owned accepted fleet receipt")
    revision = source_revision(args.mode == "fixture")
    current, ledger = parent_state(head)
    if args.mode == "source-check":
        result = source_check(current, ledger, revision, *status)
    else:
        from fixture167 import qualify

        result = qualify(current, ledger, revision, head, *status)
    print(json.dumps(dict(result, revision=revision, fleet=head, production_started=False, shared_issuance=False),
                     sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
