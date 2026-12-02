"""Stage and restore only the generation-pinned bootstrap for the next epoch 147 replay."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch143_sixth_parent_20261130_v1")]
import sixth143_inputs as shared
import successor_inputs as inputs
from following_prepare import git, need, read, reference, save, seal

BASE, PACKET = inputs.BASE, inputs.PACKET
DEST = PACKET / "intake"
SOURCE = BASE / "SOURCE.json"
RESTORE = BASE / "restore-operator-v1/restore_bound_gcs_snapshot.py"
HELPER = Path("/run/horizon-147-second-hourly-restore")
RECEIPT = DEST / "BOOTSTRAP_CUSTODY.json"
READY = BASE / "BOOTSTRAP_ACCEPTED.json"
CPU, SECONDS = 250_000, 360
MIB = shared.MIB


def directory(path, owner):
    if not path.exists():
        path.mkdir(mode=0o700)
        os.chown(path, *owner)
    info = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISDIR(info.st_mode)
         and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (*owner, 0o700)
         and info.st_dev == inputs.PRIVATE.stat().st_dev, f"foreign intake directory {path}")


def published():
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    paths = (Path(__file__), Path(inputs.__file__), Path(shared.__file__),
             HERE.parent / "restore_bound_gcs_snapshot.py")
    for path in paths:
        need(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes(),
             f"unpublished intake source {path.name}")
    return revision


def stage(packet):
    revision = published()
    helper = HERE.parent / "restore_bound_gcs_snapshot.py"
    need(reference(helper)["sha256"] == shared.RESTORE_SHA, "different qualified restore tool")
    directory(BASE, (0, 0))
    directory(PACKET, (1001, 1003))
    directory(DEST, (1001, 1003))
    source = save(SOURCE, packet)
    hashes = BASE / "qualification-checkpoints.txt"
    from closed_successor import persist
    persist(hashes, packet["native_hashes"].encode())
    hashes.chmod(0o444)
    operator = seal(RESTORE.parent, {RESTORE.name: (helper, 0o444)}, BASE / "RESTORE_PLAN.json")
    return dict(revision=revision, source=source, operator=operator, checkpoints=reference(hashes))


def require_owner(roster, _):
    owner = roster["production147_accounting"]["owner"]
    if owner is not None:
        need(owner["invocation_id"] == inputs.PREDECESSOR and owner["unit"] == inputs.UNIT
             and owner["held"] == inputs.ACTOR and owner["phase"] == "released", "different epoch 147 producer")
        return
    inputs.predecessor_terminal(inputs.source())


def quote(packet, boot, api):
    source = reference(SOURCE) if SOURCE.exists() else inputs.BOOT_METADATA
    intake = shared.Intake("second-hourly", inputs.BOOT, inputs.PREVIEW, PACKET, source,
                           packet["predecessor_invocation"], cpu_micros=CPU, runtime_seconds=SECONDS)
    bytes_required = ((boot["size"] + 4095) // 4096 * 4096) + 128 * MIB
    return shared.quote(api, bytes_required, shared.CAP_RAM, CPU, time_needed=SECONDS + 45,
                        owner_check=require_owner, intake=intake)


def prefix_quote(packet):
    published()

    def require_closed(roster, _):
        need(roster["production147_accounting"]["owner"] is None
             and not any(row["epoch"] == 147 for row in roster["base_169"]["native"]["observed_actors"]),
             "epoch 147 still has a live roster owner")

    intake = shared.Intake("second-hourly-prefix", inputs.BOOT, inputs.PREVIEW, PACKET,
                           reference(SOURCE), packet["predecessor_invocation"],
                           cpu_micros=CPU, runtime_seconds=SECONDS)
    booking, roster = shared.quote(shared.adapter(), 80 * MIB, 512 * MIB, CPU,
                                   time_needed=SECONDS + 60, owner_check=require_closed, intake=intake)
    return dict(quote=booking, roster=roster)


def manager_exit(unit):
    raw = subprocess.check_output(["/usr/bin/journalctl", "-q", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
                                   f"UNIT={unit}", f"MESSAGE_ID={inputs.DONE}"], text=True, timeout=15)
    event, = map(json.loads, raw.splitlines())
    need(event["UNIT"] == unit and event["_PID"] == "1" and event["_UID"] == "0"
         and not Path("/sys/fs/cgroup/system.slice", unit).exists(), "restore did not drain")
    return event


def accept(boot, intent, execution):
    receipt = reference(RECEIPT)
    body = read(receipt)
    target = DEST / Path(boot["name"]).name
    file = body["file"]
    info = target.lstat()
    booked = read(intent)
    need(booked["source"] == reference(SOURCE) and booked["destination"] == str(target)
         and booked["custody"] == str(RECEIPT) and booked["unit"] == execution["UNIT"]
         and booked["quote"]["fits"] and booked["tool"] == reference(RESTORE),
         "different successful bootstrap booking")
    need(body["script_sha256"] == shared.RESTORE_SHA and body["versioned_uri"] == boot["storage_url"]
         and body["snapshot_slot"] == inputs.BOOT and body["generation"] == int(boot["generation"])
         and body["destination"] == str(target) and file["size"] == boot["size"]
         and file["crc32c_base64"] == boot["crc32c_hash"] and file["md5_base64"] == boot["md5_hash"]
         and len(file["sha256"]) == 64 and all(char in "0123456789abcdef" for char in file["sha256"])
         and (file["device"], file["inode"], file["size"], file["mtime_ns"]) == inputs.identity(info)[:4]
         and target.resolve(strict=True) == target and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
         and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (1001, 1003, 0o600)
         and not body["remote_mutations"] and not body["r2_mutations"],
         "downloaded bootstrap custody changed")
    return save(READY, dict(source=reference(SOURCE), intent=intent, manager=execution, restore=receipt,
                            file=file, predecessor_invocation=inputs.PREDECESSOR,
                            independent_prefix_acceptance_required=True,
                            replay_launch_authorized=False, publication_authorized=False))


def restore(packet, boot, booking):
    if READY.exists():
        pin = reference(READY)
        receipt = read(pin)
        need(receipt["source"] == reference(SOURCE), "different accepted epoch 147 bootstrap")
        return accept(boot, receipt["intent"], receipt["manager"])
    need(read(reference(SOURCE)) == packet and booking["fits"], "source changed or exact restore quote does not fit")
    need(reference(RESTORE)["sha256"] == shared.RESTORE_SHA, "different sealed restore tool")
    route = shared.adapter()["fixed"](shared.ROUTE, shared.ROUTE_SHA)
    need(reference(Path(route["gcloud_bin"]))["sha256"] == route["gcloud_bin_sha256"], "different native GCS CLI")
    target = DEST / Path(boot["name"]).name
    if RECEIPT.exists():
        matches = []
        for path in BASE.glob("RESTORE_INTENT_*.json"):
            ref = reference(path)
            prior = read(ref)
            if prior["source"] != reference(SOURCE) or prior["destination"] != str(target):
                continue
            try:
                matches.append((ref, manager_exit(prior["unit"])))
            except ValueError:
                continue
        ((prior, event),) = matches
        return accept(boot, prior, event)
    need(all(path == target for path in DEST.iterdir()), "unexpected partial data in the bounded destination")
    stamp = time.time_ns()
    unit = f"horizon-147-second-hourly-bootstrap-{stamp}.service"
    intent = save(BASE / f"RESTORE_INTENT_{stamp}.json",
                  dict(quote=booking, unit=unit, source=reference(SOURCE), tool=reference(RESTORE),
                       destination=str(target), custody=str(RECEIPT)))
    with tempfile.TemporaryDirectory(prefix="auth-", dir=PACKET) as name:
        private = Path(name)
        os.chown(private, 1001, 1003)
        config, token = private / "config", private / "token"
        directory(config, (1001, 1003))
        with token.open("xb") as token_file:
            subprocess.run(["/usr/sbin/runuser", "-u", "sol", "--", "/usr/bin/env", "CLOUDSDK_CONFIG=/home/sol/.config/gcloud",
                            "CLOUDSDK_CORE_DISABLE_FILE_LOGGING=true", "CLOUDSDK_CORE_DISABLE_PROMPTS=1",
                            route["gcloud_bin"], "auth", "print-access-token", "--account", route["gcloud_account"]],
                           check=True, timeout=25, stdout=token_file, stderr=subprocess.DEVNULL)
            need(token_file.tell() > 20, "existing GCS session did not issue a token")
        token.chmod(0o400)
        os.chown(token, 1001, 1003)
        script = HELPER / "restore.py"
        limits = ["User=sol", "Group=horizon", "MemoryMax=768M", "MemorySwapMax=0", "CPUQuota=25%", "TasksMax=128",
                  f"RuntimeMaxSec={SECONDS}", "TimeoutStopSec=20", "ProtectSystem=strict", "ProtectHome=read-only",
                  "PrivateDevices=yes", "PrivateTmp=yes", "NoNewPrivileges=yes", "UMask=0077",
                  f"TemporaryFileSystem={HELPER}:rw,nosuid,nodev,size=2M,mode=0755",
                  f"BindReadOnlyPaths={RESTORE}:{script}", f"LimitFSIZE={boot['size']}", f"ReadWritePaths={DEST} {config}"]
        env = dict(CLOUDSDK_CONFIG=config, CLOUDSDK_AUTH_ACCESS_TOKEN_FILE=token, CLOUDSDK_CORE_DISABLE_FILE_LOGGING="true",
                   CLOUDSDK_CORE_DISABLE_PROMPTS="1", CLOUDSDK_STORAGE_PROCESS_COUNT="1", CLOUDSDK_STORAGE_THREAD_COUNT="1",
                   CLOUDSDK_STORAGE_SLICED_OBJECT_DOWNLOAD_THRESHOLD="0")
        need(booking["observer_deadline"] - time.time() > SECONDS + 45, "restore no longer fits before the scheduled observation")
        subprocess.run(["/usr/bin/systemd-run", "--quiet", "--wait", "--service-type=exec", "--unit=" + unit,
                        *["--property=" + prop for prop in limits], *[f"--setenv={key}={value}" for key, value in env.items()],
                        "--", "/usr/bin/python3", "-IB", str(script),
                        "--gcloud-bin", route["gcloud_bin"], "--gcloud-account", route["gcloud_account"],
                        "--billing-project", route["billing_project"], "--versioned-uri", boot["storage_url"],
                        "--destination", str(target), "--expected-size", str(boot["size"]),
                        "--expected-crc32c", boot["crc32c_hash"], "--expected-md5", boot["md5_hash"],
                        "--receipt", str(RECEIPT), "--filesystem", "/home/sol",
                        "--minimum-free-bytes", str(booking["floor"] + (82 + 128) * MIB)],
                       check=True, timeout=SECONDS + 30, stdout=subprocess.DEVNULL)
    return accept(boot, intent, manager_exit(unit))


def main(action):
    packet = inputs.source()
    if action == "stage":
        return stage(packet)
    if action == "prefix-quote":
        # The native terminal controller owns the operation lock through reader exit.
        return prefix_quote(packet)
    boot = read(packet["bootstrap_source"])
    api = shared.adapter()
    with api["LOCK"].open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if action == "restore":
            published()
            if READY.exists():
                accepted = read(reference(READY))
                return accept(boot, accepted["intent"], accepted["manager"])
        booking, _ = quote(packet, boot, api)
        return booking if action == "quote" else restore(packet, boot, booking)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("stage", "quote", "restore", "prefix-quote"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact intake owner")
    os.umask(0o022 if args.action == "stage" else 0o077)
    print(json.dumps(main(args.action), sort_keys=True), flush=True)
