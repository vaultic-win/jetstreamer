"""Prepare the static runtime profile for the retained epoch 266 successor."""

import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import stat
import subprocess

from epoch266_115021104_source import (
    BASE,
    BOOTSTRAP,
    LAST,
    REPLAY_RUNTIME,
    STATE as SOURCE_STATE,
    checked_inputs,
    source_after_overlap,
)
from epoch266_extension_overlap import binding, bound, record


PREVIOUS = {
    "path": str(REPLAY_RUNTIME / "profile.json"),
    "sha256": "23f2c1a293ff456d630b19d3aa6d73120297d8163aa250d6fe4d548fdd367425",
}
RUNTIME = BASE / "horizon266-window-114988961-115021104-extension-runtime-v1"
OUTPUT = BASE / "horizon266-window-115021104-static-profile-v1"
OLD_SOURCE = BASE / "horizon266-window-114988961-115013869-static-inputs-v1"
RUN_ROOT = Path("/home/ubuntu/.jetstreamer-private/checkpoint-continuation-266-window-115021104-extension-v1")
UNIT = "horizon-qualify-checkpoint-continuation-266-window-115021104-extension-v1.service"
GUARD = "horizon-266-window-115021104-extension-protective-v1.service"
DISK_CAP = 20 << 30
RUNTIME_SECONDS = 7 * 60 * 60


def render_layout(previous, old_guard):
    profile = deepcopy(previous)
    assert profile["schema"] == "foundation-epoch266-private-window-runtime-profile-v1"
    assert (profile["epoch"], profile["first_slot"], profile["last_slot"]) == (266, BOOTSTRAP + 1, 115_013_869)
    assert profile["private"] is True and profile["live_invocation_required"] is True
    assert profile["bootstrap_already_local"] is True
    assert profile["publication_authorized"] is False and profile["replay_launch_authorized"] is False
    assert (profile["guarded_whole_tree_cap_bytes"], profile["receipt_disk_bytes"]) == (16 << 30, 256 << 20)
    assert (profile["scratch_tmpfs_bytes"], profile["guard_memory_bytes"], profile["guard_cpu"]) == (128 << 30, 1 << 30, 120)
    assert old_guard["maximum_root_physical_bytes"] == profile["guarded_whole_tree_cap_bytes"]
    assert old_guard["schema"] == "jetstreamer-horizon-standalone-guard-plan-v1"
    assert old_guard["unit"] == profile["unit"] and old_guard["worker_root"] == profile["run_root"]
    old_run_root = Path(profile["run_root"])

    def move(path):
        original = Path(path)
        for old, new in ((REPLAY_RUNTIME, RUNTIME), (OLD_SOURCE, SOURCE_STATE), (old_run_root, RUN_ROOT)):
            if original.is_relative_to(old):
                return str(new / original.relative_to(old))
        return path

    old_binds = " ".join(f"{item['path']}:{item['target']}" for item in profile["readonly_bindings"])
    assert profile["properties"]["BindReadOnlyPaths"] == old_binds
    snapshot, = (item for item in profile["readonly_bindings"] if item["role"] == "snapshot")
    assert snapshot["target"] == profile["node_plan_inputs"]["snapshot"]["path"]
    assert snapshot["sha256"] == profile["node_plan_inputs"]["snapshot"]["sha256"]
    for item in profile["readonly_bindings"]:
        target = move(item["target"])
        assert target != item["target"]
        item["target"] = target

    props = profile["properties"]
    assert props["AllowedCPUs"] == props["CPUAffinity"] == "56-63"
    assert int(props["MemoryMax"]) == 256 << 30 and props["MemorySwapMax"] == "0"
    assert props["RuntimeMaxSec"] == "18000" and props["ReadWritePaths"] == str(old_run_root)
    mount, options = props["TemporaryFileSystem"].split(":", 1)
    assert Path(mount) == old_run_root / "scratch"
    assert {"exec", "noswap"}.issubset(set(options.split(",")))
    props.update(
        BindReadOnlyPaths=" ".join(f"{item['path']}:{item['target']}" for item in profile["readonly_bindings"]),
        ReadOnlyPaths=" ".join(move(path) for path in props["ReadOnlyPaths"].split()),
        ReadWritePaths=str(RUN_ROOT), RuntimeMaxSec=str(RUNTIME_SECONDS),
        TemporaryFileSystem=f"{move(mount)}:{options}",
    )
    profile["node_plan_inputs"]["snapshot"]["path"] = snapshot["target"]
    profile["node_plan_inputs"].update(producer_unit=UNIT, run_root=str(RUN_ROOT))
    for key in ("node_sha256", "source_window"):
        del profile["node_plan_inputs"][key]
    for key in ("node", "static_guard_plan"):
        del profile[key]
    profile.update(unit=UNIT, guard_unit=GUARD, run_root=str(RUN_ROOT),
                   last_slot=LAST, guarded_whole_tree_cap_bytes=DISK_CAP)
    guard = dict(old_guard, unit=UNIT, worker_root=str(RUN_ROOT),
                 maximum_root_physical_bytes=DISK_CAP, receipt_directory=str(RUNTIME / "guard-receipts"))
    return profile, guard


def exact_inputs(build_receipt):
    source_path = SOURCE_STATE / "source-window.json"
    prior, terminal = checked_inputs()
    checked = source_after_overlap(prior, terminal)
    source_ref = binding(source_path)
    assert bound(source_ref) == checked
    build_ref = binding(build_receipt)
    build = bound(build_ref)
    assert build["schema"] == "foundation-epoch266-private-restart-release-build-v1"
    assert build["feature"] == "epoch266-checkpoint-continuation-diagnostic"
    assert build["source_window"] == source_ref
    assert all(build[key] is True for key in (
        "help_passed", "exact_entrypoint_reached_plan_loader", "foreign_epoch_rejected", "missing_plan_rejected",
    ))
    assert build["replay_launched"] is False
    rev = build["revision"]
    assert re.fullmatch("[0-9a-f]{40}", rev)
    deployed = BASE / f"horizon266-window-115021104-extension-node-{rev[:9]}-v1"
    assert build_receipt == deployed / "build.json", build_receipt
    node = deployed / "jetstreamer-node"
    node_meta = node.lstat()
    assert node.resolve(strict=True) == node and node_meta.st_uid == 0 and node_meta.st_nlink == 1
    assert stat.S_ISREG(node_meta.st_mode) and stat.S_IMODE(node_meta.st_mode) == 0o555
    artifact = binding(node)
    assert artifact["sha256"] == build["artifacts"][-1]["sha256"]
    git = ["/usr/sbin/runuser", "-u", "ubuntu", "--", "/usr/bin/git", "-C",
           "/home/ubuntu/workspace/jetstreamer"]
    top = subprocess.check_output(git + ["rev-parse", "origin/account-updates"], text=True).strip()
    subprocess.run(git + ["merge-base", "--is-ancestor", rev, top], check=True)
    subprocess.run(git + [
        "grep", "-F", "-q", source_ref["sha256"], rev, "--",
        "jetstreamer-node/src/checkpoint_continuation266.rs",
    ], check=True)
    return source_ref, build_ref, artifact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check-template", action="store_true")
    mode.add_argument("--prepare", type=Path, metavar="SEALED_BUILD_RECEIPT")
    args = parser.parse_args()
    if not __debug__ or os.geteuid() != 0:
        raise SystemExit("run with root and assertions enabled")
    os.umask(0o077)
    previous = bound(PREVIOUS)
    profile, guard = render_layout(previous, bound(previous["static_guard_plan"]))
    if args.check_template:
        print(json.dumps({"predecessor": PREVIOUS, "profile_layout": profile, "static_guard_template": guard}, sort_keys=True))
        return
    source, build, node = exact_inputs(args.prepare)
    assert bound(source)["bootstrap_custody"] == profile["bootstrap_custody"]
    OUTPUT.mkdir(mode=0o700, exist_ok=True)
    assert OUTPUT.resolve() == OUTPUT and OUTPUT.stat().st_uid == 0
    assert stat.S_IMODE(OUTPUT.stat().st_mode) == 0o700
    profile["node"] = node
    profile["node_plan_inputs"].update(node_sha256=node["sha256"], source_window=source)
    profile["static_guard_plan"] = record(OUTPUT, "static-guard.json", guard)
    profile_ref = record(OUTPUT, "profile.json", profile)
    print(json.dumps(record(OUTPUT, "preparation.json", {
        "schema": "foundation-epoch266-115021104-static-profile-preparation-v1",
        "source_window": source, "node_build": build, "profile": profile_ref,
        "runtime_directory": str(RUNTIME), "runtime_mount_and_guard_qualified": False,
        "admission_issued": False, "publication_authorized": False,
    })))


if __name__ == "__main__":
    main()
