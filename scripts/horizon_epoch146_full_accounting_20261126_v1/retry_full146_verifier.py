"""Resume the original epoch 146 full verification inside its retained booking."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]
from closed146_compute import DISPATCH, PLAN, ROOT, STATE, TERMINAL, VERIFIER_RAM, native
from following_prepare import git, need, read, reference, save
from prepare_73847915_bootstrap import LOCK, current

RETRY = STATE / "current-reader-verification-v2"
CANDIDATE = dict(path=str(RETRY / "RETRY_CANDIDATE.json"),
                 sha256="9d1ce12443a14f7e594be4700146d7551037bd38ff294ddaf0a86c72d5245b30")
UNIT = "horizon-146-archive-full-verification-20261201-v2.service"
SEPARATE_REPLAY_INPUTS = {
    # The historical v1.6.20 worker is outside the ordinary reader's workspace and depfile.
    "historical-runtime/fixtures/epoch229-98947168-tx577.bin",
    "historical-runtime/v1_6_20/vendor/solana-program-1.6.20/src/epoch229_hourly_demotion.rs",
    "historical-runtime/v1_6_20/vendor/solana-runtime-1.6.20/src/epoch229_bank_trace.rs",
    "historical-runtime/v1_6_20/worker/Cargo.toml",
    "historical-runtime/v1_6_20/worker/src/epoch229_profile.rs",
    "historical-runtime/v1_6_20/worker/src/epoch230_bank.rs",
    "historical-runtime/v1_6_20/worker/src/runtime.rs",
    "jetstreamer-utils/src/horizon_standalone_guard_bin.rs",
    "jetstreamer-utils/src/horizon_standalone_guard_split227.rs",
}


def scope():
    candidate = read(CANDIDATE)
    opening = candidate["previous_manager"]
    plan, dispatch = read(PLAN), read(DISPATCH)
    archive = candidate["archive"]
    old = native(opening["Id"])
    need(candidate["schema"] == "horizon-146-full-verifier-timeout-retry-v1"
         and candidate["unit"] == UNIT
         and candidate["previous_plan"] == PLAN and candidate["previous_dispatch"] == DISPATCH
         and candidate["terminal"] == plan["terminal"] == TERMINAL
         and candidate["qualification"] == plan["qualification"]
         and candidate["reader"] == plan["reader"] == reference(candidate["reader"]["path"])
         and candidate["argv"] == dispatch["argv"] == ["/usr/bin/env", *plan["argv"]]
         and candidate["preserved_boundary"] == dict(previous_slot=63_071_999, terminal_slot=63_503_999)
         and candidate["previous_verified_positions"] == 416_405 and candidate["required_positions"] == 432_000
         and candidate["producer_memory_bytes"] == plan["memory_max"] == VERIFIER_RAM
         and candidate["cpu_quota_micros"] == plan["cpu_quota_micros_per_second"] == 1_000_000
         and candidate["runtime_max_seconds"] == 21_600 and not candidate["publication_authorized"]
         and old["Id"] == plan["unit"] and old["ActiveState"] == "failed"
         and old["InvocationID"] == opening["InvocationID"] == dispatch["unit"]["InvocationID"]
         and old["MainPID"] == old["ControlPID"] == "0" and not (old["Job"] or old["ControlGroup"]),
         "different or still running epoch 146 verifier")
    path = Path(archive["path"])
    st = path.stat()
    need(path.resolve(strict=True) == path and read(TERMINAL)["archive"] == archive == plan["archive"]
         and (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
         == tuple(archive[k] for k in ("device", "inode", "bytes", "mtime_ns", "ctime_ns"))
         and Path(archive["sidecar"]).read_text() == f"{archive['sha256']}  {path.name}\n",
         "epoch 146 archive or checksum changed")
    accepted = read(candidate["qualification"])
    build = read(accepted["source_build_evidence"][0])
    revision, head = [git(REPO, "rev-parse", ref).decode().strip() for ref in ("HEAD", "origin/account-updates")]
    reviewed = candidate["reviewed_branch"]
    for ancestor, successor in ((revision, head), (accepted["reader_commit"], reviewed), (reviewed, head)):
        git(REPO, "merge-base", "--is-ancestor", ancestor, successor)
    need(git(REPO, "show", f"{revision}:{Path(__file__).relative_to(REPO)}") == Path(__file__).read_bytes()
         and accepted["source_artifact_correspondence_accepted"]
         and accepted["full_and_plugin_capabilities_accepted"] and accepted["reader_commit"] == build["commit"]
         and accepted["full_verifier"] == candidate["reader"] and accepted["minimum_thread_stack_bytes"] == 67_108_864
         and not git(REPO, "diff", "--name-only", build["commit"], head, "--", *build["compiled_inputs"])
         and set(git(REPO, "diff", "--name-only", reviewed, head, "--", *build["source_scope"]).decode().splitlines())
         <= SEPARATE_REPLAY_INPUTS, "unpublished operator or changed compiled reader inputs")
    return candidate, dict(revision=revision, reader_equivalent_through=head)


def launch():
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        candidate, source = scope()
        before = current()
        (_, provider), (_, writer) = before
        whole = runpy.run_path(str(provider / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
        booking = whole["closed146_compute_return"]
        latest = max(ROOT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda path: path.stat().st_mtime_ns)
        need(current() == before and whole["writer"] == reference(writer) and whole["fleet"] == reference(latest)
             and whole["package"] == reference(provider / "deployment-seal-receipt.json")
             and read(whole["fleet"])["owner"] == "/root" and not whole["preparation_only"]
             and not whole["resource_credit_bytes"] and whole["ram_margin"] >= 0
             and booking["terminal"] == TERMINAL and booking["verification_plan"] == PLAN
             and booking["verifier_dispatch"] == DISPATCH and booking["verifier_ram"] == VERIFIER_RAM
             and booking["returned_cpu"] == booking["physical_credit_bytes"] == 0,
             "epoch 146 verifier booking changed")
        state = native(UNIT)
        need(state["ActiveState"] == "inactive" and not (state["Job"] or state["ControlGroup"])
             and not (RETRY / "INTENT.json").exists(), "reconcile the earlier epoch 146 retry")
        intent = save(RETRY / "INTENT.json", dict(
            candidate=CANDIDATE, **source, unit=UNIT, fleet=whole["fleet"], package=whole["package"],
            writer=whole["writer"], booking=booking, archive_publication_authorized=False))
        properties = [
            "User=sol", "Group=horizon", f"MemoryMax={VERIFIER_RAM}", "MemorySwapMax=0",
            "CPUQuota=100%", "TasksMax=48", "IOWeight=40", "Nice=10", "RuntimeMaxSec=6h",
            "ProtectSystem=strict", "ProtectHome=read-only", "PrivateTmp=yes", "PrivateDevices=yes",
            "PrivateNetwork=yes", "NoNewPrivileges=yes", "LimitCORE=0", "KillMode=control-group", "UMask=0077",
            f"BindReadOnlyPaths={candidate['reader']['path']}:{candidate['argv'][1]}:rbind",
            f"StandardOutput=append:{RETRY / 'full.stdout'}", f"StandardError=append:{RETRY / 'full.stderr'}",
        ]
        subprocess.run(["/usr/bin/systemd-run", "--quiet", "--service-type=exec", f"--unit={UNIT}",
                        "--setenv=RUST_MIN_STACK=67108864", *[f"--property={value}" for value in properties],
                        "--", *candidate["argv"]], check=True)
        running = native(UNIT)
        need(running["ActiveState"] == "active" and int(running["MainPID"]) > 1 and running["InvocationID"]
             and running["MemoryMax"] == str(VERIFIER_RAM) and running["MemorySwapMax"] == "0"
             and running["CPUQuotaPerSecUSec"] == "1s", "epoch 146 verifier failed its native start")
        return save(RETRY / "DISPATCH.json", dict(intent=intent, native=running))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "launch"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the retained archive verifier owner")
    os.umask(0o077)
    result = scope()[1] if args.mode == "check" else launch()
    print(json.dumps(result, sort_keys=True), flush=True)
