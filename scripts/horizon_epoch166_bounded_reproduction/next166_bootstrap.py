"""Restore a generation-pinned epoch 166 bootstrap under a fresh native quote."""

import argparse
from dataclasses import dataclass
import fcntl
import grp
import json
import os
from pathlib import Path
import pwd
import stat
import subprocess
import sys
import tempfile
import time
from types import ModuleType

sys.path.insert(0, str(Path(__file__).resolve().parent))
import following166_capacity as following
import next166_capacity as capacity
import next_checkpoint166_capacity as successor
import next_checkpoint166_inputs as verified_successor
import next_checkpoint166_72029823_inputs as after_72029823
import next_checkpoint166_72036831_inputs as after_72036831
import next_checkpoint166_72043593_inputs as after_72043593
import next_checkpoint166_72050466_inputs as after_72050466
import next_checkpoint166_72057246_restore as after_72057246
import next_checkpoint166_72064215_restore as after_72064215
from capture_enrollment_runtime import CGROUP, SUCCESS, document, latest_fleet, need, read, stable
from following_prepare import git, reference, save

HOME_FILESYSTEM = Path("/home/sol")
STAGING = (HOME_FILESYSTEM / ".jetstreamer-private/epoch166-independent-cold-20261120-v1"
           / "bootstrap-from-72004310-20261202-v1")
CLOUD_ROUTE = dict(
    path="/var/lib/jetstreamer/horizon_runtime_data/epoch162-thirtysecond-input-20261202-v1/project-route.json",
    sha256="bc37ddd0974e5d6de0033223a499b2e2e2f834e207b51f9acb1a6c2e16fb3b19",
)
RESTORER = Path("/usr/local/lib/jetstreamer/restore-bound-gcs-snapshot-20261011-v2.py")
RESTORER_SHA = "38a2b4bf9d3e854694e114caaf04ca92599dc131ce2db4d407962c190d7c325a"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
COMPLETED = capacity.NEXT_INPUT / "BOOTSTRAP_RESTORED.json"
PYTHON = "/usr/bin/python3"


@dataclass(frozen=True)
class RestoreScope:
    pricing: ModuleType
    state: Path
    staging: Path

    @property
    def custody(self):
        return self.staging / "BOOTSTRAP_CUSTODY.json"


SCOPES = {
    capacity.BOOT: RestoreScope(capacity, capacity.NEXT_INPUT, STAGING),
    following.BOOT: RestoreScope(following, following.STATE,
                                  STAGING.with_name("bootstrap-from-72010490-20261202-v1")),
    successor.BOOT: RestoreScope(successor, successor.STATE,
                                 STAGING.with_name("bootstrap-from-72016542-20261203-v1")),
    verified_successor.BOOT: RestoreScope(verified_successor, verified_successor.STATE,
                                          STAGING.with_name("bootstrap-from-72022913-20261203-v1")),
    after_72029823.BOOT: RestoreScope(after_72029823, after_72029823.STATE,
                                     STAGING.with_name("bootstrap-from-72029823-20261203-v1")),
    after_72036831.BOOT: RestoreScope(after_72036831, after_72036831.STATE,
                                     STAGING.with_name("bootstrap-from-72036831-20261203-v1")),
    after_72043593.BOOT: RestoreScope(after_72043593, after_72043593.STATE,
                                     STAGING.with_name("bootstrap-from-72043593-20261203-v1")),
    after_72050466.BOOT: RestoreScope(after_72050466, after_72050466.STATE,
                                     STAGING.with_name("bootstrap-from-72050466-20261203-v1")),
    after_72057246.BOOT: RestoreScope(after_72057246, after_72057246.STATE,
                                     STAGING.with_name("bootstrap-from-72057246-20261204-v1")),
    after_72064215.BOOT: RestoreScope(after_72064215, after_72064215.STATE,
                                     STAGING.with_name("bootstrap-from-72064215-20261204-v1")),
}


def checked_operator(scope):
    git_root = Path(__file__).resolve().parents[2]
    revision = git(git_root, "rev-parse", "HEAD").decode().strip()
    git(git_root, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    members = {Path(__file__), Path(capacity.__file__), Path(scope.pricing.__file__)}
    if scope.pricing in (verified_successor, after_72029823, after_72036831, after_72043593, after_72050466,
                          after_72057246, after_72064215):
        members.add(Path(successor.__file__))
    if scope.pricing in (after_72029823, after_72036831, after_72043593, after_72050466, after_72057246, after_72064215):
        members.add(Path(verified_successor.__file__))
    if scope.pricing in (after_72036831, after_72043593, after_72050466, after_72057246, after_72064215):
        members.add(Path(after_72029823.__file__))
    if scope.pricing in (after_72050466, after_72057246, after_72064215):
        import following166_verify
        import next166_enrollment
        import next166_terminal_event

        members.update(Path(module.__file__) for module in
                       (following166_verify, next166_enrollment, next166_terminal_event))
    if scope.pricing in (after_72057246, after_72064215):
        members.update(Path(module.__file__) for module in (after_72050466, after_72057246.inputs))
    if scope.pricing is after_72064215:
        members.update(Path(module.__file__) for module in (after_72057246, after_72064215.inputs))
    for member in members:
        need(git(git_root, "show", f"{revision}:{member.relative_to(git_root)}") == member.read_bytes(),
             "epoch 166 bootstrap source differs from account-updates")
    tool = stable(RESTORER, RESTORER_SHA)[0]
    cloud = read(CLOUD_ROUTE)
    stable(cloud["gcloud_bin"], cloud["gcloud_bin_sha256"])
    return revision, tool, cloud


def private_directory(path, uid, gid):
    path_info = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISDIR(path_info.st_mode)
         and (path_info.st_uid, path_info.st_gid, stat.S_IMODE(path_info.st_mode)) == (uid, gid, 0o700)
         and path_info.st_dev == HOME_FILESYSTEM.stat().st_dev,
         "different campaign bootstrap staging directory")


def deadline(quote):
    fleet = read(quote["fleet"])
    timer = fleet["sole_next_timer"]
    need(timer.startswith("horizon-observer-") and timer.endswith(".timer") and "/" not in timer,
         "unexpected fleet clock")
    due = subprocess.check_output(
        ["/usr/bin/systemctl", "show", timer, "-pNextElapseUSecRealtime", "--value"], text=True, timeout=12,
    ).strip()
    return int(subprocess.check_output(["/usr/bin/date", "-u", "-d", due, "+%s"], timeout=10))


def accepted(scope, booking, unit, target, bootstrap, uid, *, epoch=166):
    custody = scope.custody
    file_info = custody.lstat()
    need(custody.resolve(strict=True) == custody and stat.S_ISREG(file_info.st_mode)
         and file_info.st_uid == uid and file_info.st_nlink == 1
         and stat.S_IMODE(file_info.st_mode) == 0o600 and file_info.st_size <= 65536,
         "different generation restore custody file")
    result = json.loads(custody.read_bytes())
    file = result["file"]
    meta = target.lstat()
    keys = (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns, meta.st_uid)
    need(target.resolve(strict=True) == target and stat.S_ISREG(meta.st_mode)
         and meta.st_nlink == 1 and meta.st_uid == uid and stat.S_IMODE(meta.st_mode) == 0o600
         and keys == tuple(file[key] for key in ("device", "inode", "size", "mtime_ns", "uid"))
         and result["destination"] == str(target) and result["snapshot_slot"] == scope.pricing.BOOT
         and result["versioned_uri"] == bootstrap["storage_url"]
         and result["generation"] == int(bootstrap["generation"])
         and result["script_sha256"] == RESTORER_SHA and file["size"] == bootstrap["size"]
         and file["crc32c_base64"] == bootstrap["crc32c_hash"] and file["md5_base64"] == bootstrap["md5_hash"]
         and not result["remote_mutations"] and not result["r2_mutations"],
         "restored epoch 166 snapshot differs from its generation or receipt")
    manager = subprocess.check_output(
        ["/usr/bin/systemctl", "show", unit, "-pActiveState,Result,ExecMainStatus"],
        text=True, timeout=12,
    ).splitlines()
    journal = subprocess.check_output(
        ["/usr/bin/journalctl", "-q", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
         "UNIT=" + unit, "MESSAGE_ID=" + SUCCESS],
        text=True, timeout=15,
    )
    event, = map(json.loads, journal.splitlines())
    need(set(manager) == {"ActiveState=inactive", "Result=success", "ExecMainStatus=0"}
         and event["UNIT"] == unit and len(event["INVOCATION_ID"]) == 32
         and not (CGROUP / unit).exists(),
         "restore service did not exit and drain successfully")
    return dict(schema=f"horizon-{epoch}-generation-bootstrap-restored-v1", epoch=epoch, slot=scope.pricing.BOOT,
                booking=booking, unit=unit, invocation=event["INVOCATION_ID"],
                exit_cursor=event["__CURSOR"], snapshot=result["file"], path=str(target),
                custody=reference(custody), replay_admitted=False)


def fetch(scope, bootstrap, cloud, quote, unit, target, uid, gid, *, expected_sha256=None,
          runtime_seconds=240):
    with tempfile.TemporaryDirectory(prefix="cloud-", dir=scope.staging) as scratch:
        directory = Path(scratch)
        os.chown(directory, uid, gid)
        config = directory / "config"
        config.mkdir(mode=0o700)
        os.chown(config, uid, gid)
        token = directory / "token"
        with token.open("xb") as stream:
            subprocess.run(
                ["/usr/sbin/runuser", "-u", "sol", "--", "/usr/bin/env",
                 "CLOUDSDK_CONFIG=/home/sol/.config/gcloud", "CLOUDSDK_CORE_DISABLE_FILE_LOGGING=true",
                 "CLOUDSDK_CORE_DISABLE_PROMPTS=1", cloud["gcloud_bin"], "auth", "print-access-token",
                 "--account", cloud["gcloud_account"]],
                stdout=stream, stderr=subprocess.DEVNULL, check=True, timeout=25,
            )
            need(stream.tell() > 20, "configured snapshot account returned no access token")
        token.chmod(0o400)
        os.chown(token, uid, gid)
        need(quote["fleet"] == latest_fleet() and deadline(quote) - time.time() > runtime_seconds + 45,
             "the fleet changed or restore would cross the next scheduled observation")
        properties = (
            "User=sol", "Group=horizon", "MemoryMax=768M", "MemorySwapMax=0", "CPUQuota=50%",
            "TasksMax=128", f"RuntimeMaxSec={runtime_seconds}", "TimeoutStopSec=20", "ProtectSystem=strict",
            "ProtectHome=read-only", "NoNewPrivileges=yes", "PrivateTmp=yes", "PrivateDevices=yes",
            "UMask=0077", f"LimitFSIZE={bootstrap['size']}", f"ReadWritePaths={scope.staging}",
        )
        environment = dict(
            CLOUDSDK_CONFIG=str(config), CLOUDSDK_AUTH_ACCESS_TOKEN_FILE=str(token),
            CLOUDSDK_CORE_DISABLE_FILE_LOGGING="true", CLOUDSDK_CORE_DISABLE_PROMPTS="1",
            CLOUDSDK_STORAGE_PROCESS_COUNT="1", CLOUDSDK_STORAGE_THREAD_COUNT="1",
            CLOUDSDK_STORAGE_SLICED_OBJECT_DOWNLOAD_THRESHOLD="0",
        )
        expected_digest = () if expected_sha256 is None else ("--expected-sha256", expected_sha256)
        subprocess.run(
            ["/usr/bin/systemd-run", "--quiet", "--wait", "--service-type=exec", "--unit=" + unit,
             *("--property=" + value for value in properties),
             *(f"--setenv={key}={value}" for key, value in environment.items()),
             "--", PYTHON, "-IB", str(RESTORER), "--gcloud-bin", cloud["gcloud_bin"],
             "--gcloud-account", cloud["gcloud_account"], "--billing-project", cloud["billing_project"],
             "--versioned-uri", bootstrap["storage_url"], "--destination", str(target),
             "--expected-size", str(bootstrap["size"]), "--expected-crc32c", bootstrap["crc32c_hash"],
             "--expected-md5", bootstrap["md5_hash"], *expected_digest, "--receipt", str(scope.custody),
             "--filesystem", str(HOME_FILESYSTEM), "--minimum-free-bytes",
             str(quote["protected_raw_floor_bytes"] + 128 * capacity.MIB)],
            check=True, timeout=runtime_seconds + 35,
        )


def restore(scope, revision, tool, cloud, source, bootstrap):
    uid, gid = pwd.getpwnam("sol").pw_uid, grp.getgrnam("horizon").gr_gid
    target = scope.staging / Path(bootstrap["name"]).name
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if scope.custody.exists():
            private_directory(scope.staging, uid, gid)
            private_directory(scope.state, 0, 0)
            booking_path = max(scope.state.glob("BOOTSTRAP_BOOKING_*.json"))
            pin, booking = document(booking_path)
            need(booking["source"] == source and booking["restorer"] == tool
                 and booking["archive"] == bootstrap and booking["target"] == str(target),
                 "unrelated epoch 166 bootstrap booking")
            result = accepted(scope, pin, booking["unit"], target, bootstrap, uid)
        else:
            quote = scope.pricing.projection()
            remaining_time = deadline(quote) - time.time()
            print(json.dumps(dict(fleet=quote["fleet"], margins=quote["bootstrap"]["margin"],
                                  seconds_until_observer=remaining_time)), flush=True)
            need(quote["source"] == source and quote["bootstrap"]["fits"],
                 "epoch 166 bootstrap does not fit the live resources")
            need(remaining_time > 345, "epoch 166 bootstrap does not fit the live window")
            scope.state.mkdir(mode=0o700, exist_ok=True)
            private_directory(scope.state, 0, 0)
            if not scope.staging.exists():
                scope.staging.mkdir(mode=0o700)
                os.chown(scope.staging, uid, gid)
            private_directory(scope.staging, uid, gid)
            contents = set(scope.staging.iterdir())
            need(contents <= {target} and (not contents or target.is_file() and not target.is_symlink()),
                 "epoch 166 bootstrap staging has unrelated contents")
            stamp = time.time_ns()
            unit = f"horizon-166-generation-input-{stamp}.service"
            booking = save(scope.state / f"BOOTSTRAP_BOOKING_{stamp}.json", dict(
                source=source, revision=revision, restorer=tool, cloud=CLOUD_ROUTE, unit=unit,
                archive=bootstrap, target=str(target), quote=quote, exclusive_lock_through_exit=True,
            ))
            print(json.dumps(dict(booking=booking, margins=quote["bootstrap"]["margin"])), flush=True)
            fetch(scope, bootstrap, cloud, quote, unit, target, uid, gid)
            result = accepted(scope, booking, unit, target, bootstrap, uid)
        return save(scope.state / "BOOTSTRAP_RESTORED.json", result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "quote", "restore", "bind"))
    parser.add_argument("--bootstrap-slot", type=int, choices=SCOPES, default=capacity.BOOT)
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the epoch 166 checkpoint operator")
    os.umask(0o077)
    scope = SCOPES[args.bootstrap_slot]
    revision, tool, cloud = checked_operator(scope)
    if args.action == "bind":
        need(scope.pricing in (successor, verified_successor, after_72029823, after_72036831,
                               after_72043593, after_72050466),
             "the requested slot already has a bound source")
        print(json.dumps(scope.pricing.bind(), sort_keys=True), flush=True)
        return
    source, _, bootstrap = scope.pricing.checked_source()
    if args.action == "restore":
        result = restore(scope, revision, tool, cloud, source, bootstrap)
    elif args.action == "quote":
        result = scope.pricing.projection()
    else:
        result = dict(source=source, revision=revision, restorer=tool, generation=bootstrap["generation"],
                      size=bootstrap["size"], staged_archive=str(scope.staging / Path(bootstrap["name"]).name))
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
