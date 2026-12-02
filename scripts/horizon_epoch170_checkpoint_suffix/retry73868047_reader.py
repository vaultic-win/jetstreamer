"""Build the native reader and collect the exact guarded epoch 170 retry terminal."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hourly_73773645_reader_build import build_reader, checked_bindings
from hourly_73841166_close import LOCK, close
from following_prepare import ROOT as RUNTIME, git, need, read, reference

ROOT = RUNTIME / "epoch170-from-73868047-ram-20261201-v1/retry-v1"
UNIT = "horizon-qualify-170-from-73868047-ram-20261201-v1.service"
IID = "a9b731e0cd3a466f9a022e6f97e95d67"
SCOPE = dict(path=str(ROOT / "RETRY_WRITER_INTERFACE.json"),
             sha256="3de2848a41a72a5f130795cbd77561bec3561bee3847a7cd4103d7c244913de7")
VERIFY_UNIT = "horizon-170-73871796-independent-close-v1.service"
SLOTS = (73_868_047, 73_871_796)


def bindings():
    return checked_bindings(ROOT, SCOPE, UNIT, IID,
                            "bc852aa895278fe3afa62e23c60fe56c0a6319e4d7344c808a65871fde9f086c",
                            "4f65e5384dc2ec8d849d244cc85d2cf459fa0f0fce45b7640c7d5c6d424c7879")


def collect(build):
    source = Path(__file__).resolve()
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    custody = HERE / "hourly_73841166_close.py"
    for path in (source, custody):
        need(path.read_bytes() == git(repo, "show", f"{revision}:{path.relative_to(repo)}"),
             "unpublished terminal collector")
    qualified = read(build)
    binary = Path(qualified["binary"]["path"])
    need(qualified["bindings"] == bindings() and reference(binary) == qualified["binary"]
         and binary.parent == Path(build["path"]).parent and binary.name == "hourly-checkpoints",
         "different retry reader qualification")
    (ROOT / "hourly-exit").mkdir(mode=0o700, exist_ok=True)
    subprocess.run([str(binary), "capture-exit"], check=True)
    output = ROOT / "native-closed-v1"
    output.mkdir(mode=0o700, exist_ok=True)
    report = output / "REPORT.json"
    if not report.exists():
        subprocess.run([
            "/usr/bin/systemd-run", "--quiet", "--unit=" + VERIFY_UNIT,
            "--property=RemainAfterExit=yes", "--property=Type=oneshot", "--property=TimeoutStartSec=30min",
            "--property=CPUQuota=25%", "--property=MemoryMax=512M", "--property=MemorySwapMax=0",
            "--property=TasksMax=64", "--property=PrivateNetwork=yes", "--property=ProtectSystem=strict",
            "--property=ProtectHome=read-only", "--property=UMask=0077",
            "--property=StandardOutput=file:" + str(report), "--", str(binary), "closed",
        ], check=True)
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return close(True, reader=sys.modules[__name__], build=build, verify_unit=VERIFY_UNIT, slots=SLOTS)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    parsers = cli.add_subparsers(dest="mode", required=True)
    parsers.add_parser("check")
    parsers.add_parser("build")
    collector = parsers.add_parser("collect")
    collector.add_argument("build", type=Path)
    collector.add_argument("sha256")
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the private checkpoint receipt owner")
    os.umask(0o077)
    if args.mode == "build":
        build_reader(ROOT, SCOPE, SLOTS[0], "retry73868047_checkpoints.rs", bindings, Path(__file__),
                     cpu_quota=25_000)
    else:
        result = bindings() if args.mode == "check" else collect(dict(path=str(args.build), sha256=args.sha256))
        print(json.dumps(result, sort_keys=True), flush=True)
