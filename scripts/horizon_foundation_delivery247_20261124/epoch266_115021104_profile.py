"""Prepare the static runtime profile for the retained epoch 266 successor."""

import argparse
from copy import deepcopy
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import stat
import subprocess

from epoch266_115021104_source import (
    AFTER_115028054,
    AFTER_115034707,
    AFTER_115040225,
    AFTER_115046201,
    BASE,
    BOOTSTRAP,
    CURRENT,
    FOLLOWING,
    SourceWindow,
    checked_inputs,
    source_after_overlap,
)
from epoch266_extension_overlap import binding, bound, record


@dataclass(frozen=True)
class ProfileWindow:
    source: SourceWindow
    previous_profile_sha256: str
    previous_disk_gib: int
    previous_hours: int
    disk_gib: int
    hours: int

    @property
    def last_slot(self):
        return self.source.last_slot

    @property
    def previous_profile(self):
        return {
            "path": str(self.source.previous_runtime / "profile.json"),
            "sha256": self.previous_profile_sha256,
        }

    @property
    def runtime(self):
        return BASE / f"horizon266-window-{BOOTSTRAP + 1}-{self.last_slot}-extension-runtime-v1"

    @property
    def run_root(self):
        return Path("/home/ubuntu/.jetstreamer-private") / f"checkpoint-continuation-266-window-{self.last_slot}-extension-v1"

    @property
    def output(self):
        return BASE / f"horizon266-window-{self.last_slot}-static-profile-v1"


CURRENT_PROFILE = ProfileWindow(
    CURRENT, "23f2c1a293ff456d630b19d3aa6d73120297d8163aa250d6fe4d548fdd367425", 16, 5, 20, 7,
)
FOLLOWING_PROFILE = ProfileWindow(
    FOLLOWING, "300d20ed00c6915c4a55cfdd2fea32d90b541102b41bc377078931fbdfcae974", 20, 7, 24, 8,
)
AFTER_115028054_PROFILE = ProfileWindow(
    AFTER_115028054, "23be8e3cbb01fabcc5864ddcbda9542359221452b024c3567c2dcf9fe337394b",
    24, 8, 26, 10,
)
AFTER_115034707_PROFILE = ProfileWindow(
    AFTER_115034707, "93bac568cb180d85bb9240839951379cb3ce581bb8b0446ef4ae205093001558",
    26, 10, 28, 11,
)
AFTER_115040225_PROFILE = ProfileWindow(
    AFTER_115040225, "d013d9ff0bbcc2e647c121279e876f271ec792ffc77813a54535b373f25b9a1a",
    28, 11, 32, 12,
)
AFTER_115046201_PROFILE = ProfileWindow(
    AFTER_115046201, "886badfead44b70b57047278236f7b7a8bebe33607b9a67d27b2c1440624ed9a",
    32, 12, 36, 14,
)


def render_layout(previous, old_guard, window=CURRENT_PROFILE):
    profile = deepcopy(previous)
    last, closed = window.last_slot, window.source.previous_slot
    run_root = window.run_root
    unit = f"horizon-qualify-checkpoint-continuation-266-window-{last}-extension-v1.service"
    guard_unit = f"horizon-266-window-{last}-extension-protective-v1.service"
    disk_cap = window.disk_gib << 30
    assert profile["schema"] == "foundation-epoch266-private-window-runtime-profile-v1"
    assert (profile["epoch"], profile["first_slot"], profile["last_slot"]) == (266, BOOTSTRAP + 1, closed)
    assert profile["private"] is True and profile["live_invocation_required"] is True
    assert profile["bootstrap_already_local"] is True
    assert profile["publication_authorized"] is False and profile["replay_launch_authorized"] is False
    assert (profile["guarded_whole_tree_cap_bytes"], profile["receipt_disk_bytes"]) == (
        window.previous_disk_gib << 30, 256 << 20,
    )
    assert (profile["scratch_tmpfs_bytes"], profile["guard_memory_bytes"], profile["guard_cpu"]) == (128 << 30, 1 << 30, 120)
    assert old_guard["maximum_root_physical_bytes"] == profile["guarded_whole_tree_cap_bytes"]
    assert old_guard["schema"] == "jetstreamer-horizon-standalone-guard-plan-v1"
    assert old_guard["unit"] == profile["unit"] and old_guard["worker_root"] == profile["run_root"]
    old_run_root = Path(profile["run_root"])
    old_source = Path(window.source.previous_source["path"]).parent
    relocations = (
        (window.source.previous_runtime, window.runtime),
        (old_source, window.source.state),
        (old_run_root, run_root),
    )

    def move(path):
        original = Path(path)
        for old, new in relocations:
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
    assert props["RuntimeMaxSec"] == str(window.previous_hours * 3600)
    assert props["ReadWritePaths"] == str(old_run_root)
    mount, options = props["TemporaryFileSystem"].split(":", 1)
    assert Path(mount) == old_run_root / "scratch"
    assert {"exec", "noswap"}.issubset(set(options.split(",")))
    props.update(
        BindReadOnlyPaths=" ".join(f"{item['path']}:{item['target']}" for item in profile["readonly_bindings"]),
        ReadOnlyPaths=" ".join(move(path) for path in props["ReadOnlyPaths"].split()),
        ReadWritePaths=str(run_root), RuntimeMaxSec=str(window.hours * 3600),
        TemporaryFileSystem=f"{move(mount)}:{options}",
    )
    profile["node_plan_inputs"]["snapshot"]["path"] = snapshot["target"]
    profile["node_plan_inputs"].update(producer_unit=unit, run_root=str(run_root))
    for key in ("node_sha256", "source_window"):
        del profile["node_plan_inputs"][key]
    for key in ("node", "static_guard_plan"):
        del profile[key]
    profile.update(unit=unit, guard_unit=guard_unit, run_root=str(run_root),
                   last_slot=last, guarded_whole_tree_cap_bytes=disk_cap)
    guard = dict(old_guard, unit=unit, worker_root=str(run_root),
                 maximum_root_physical_bytes=disk_cap, receipt_directory=str(window.runtime / "guard-receipts"))
    return profile, guard


def exact_inputs(build_receipt, window=CURRENT_PROFILE):
    source_path = window.source.state / "source-window.json"
    prior, terminal = checked_inputs(window.source)
    checked = source_after_overlap(prior, terminal, window.source)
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
    deployed = BASE / f"horizon266-window-{window.last_slot}-extension-node-{rev[:9]}-v1"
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
    windows = parser.add_mutually_exclusive_group()
    windows.add_argument("--window-115028054", dest="window", action="store_const", const=FOLLOWING_PROFILE)
    windows.add_argument("--window-115034707", dest="window", action="store_const", const=AFTER_115028054_PROFILE)
    windows.add_argument("--window-115040225", dest="window", action="store_const", const=AFTER_115034707_PROFILE)
    windows.add_argument("--window-115046201", dest="window", action="store_const", const=AFTER_115040225_PROFILE)
    windows.add_argument("--window-115052244", dest="window", action="store_const", const=AFTER_115046201_PROFILE)
    parser.set_defaults(window=CURRENT_PROFILE)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check-template", action="store_true")
    mode.add_argument("--prepare", type=Path, metavar="SEALED_BUILD_RECEIPT")
    args = parser.parse_args()
    if not __debug__ or os.geteuid() != 0:
        raise SystemExit("run with root and assertions enabled")
    os.umask(0o077)
    window = args.window
    previous = bound(window.previous_profile)
    profile, guard = render_layout(previous, bound(previous["static_guard_plan"]), window)
    if args.check_template:
        print(json.dumps({"predecessor": window.previous_profile, "profile_layout": profile, "static_guard_template": guard}, sort_keys=True))
        return
    source, build, node = exact_inputs(args.prepare, window)
    assert bound(source)["bootstrap_custody"] == profile["bootstrap_custody"]
    output = window.output
    output.mkdir(mode=0o700, exist_ok=True)
    assert output.resolve() == output and output.stat().st_uid == 0
    assert stat.S_IMODE(output.stat().st_mode) == 0o700
    profile["node"] = node
    profile["node_plan_inputs"].update(node_sha256=node["sha256"], source_window=source)
    profile["static_guard_plan"] = record(output, "static-guard.json", guard)
    profile_ref = record(output, "profile.json", profile)
    print(json.dumps(record(output, "preparation.json", {
        "schema": f"foundation-epoch266-{window.last_slot}-static-profile-preparation-v1",
        "source_window": source, "node_build": build, "profile": profile_ref,
        "runtime_directory": str(window.runtime), "runtime_mount_and_guard_qualified": False,
        "admission_issued": False, "publication_authorized": False,
    })))


if __name__ == "__main__":
    main()
