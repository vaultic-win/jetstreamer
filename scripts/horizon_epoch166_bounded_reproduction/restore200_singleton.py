"""Book and restore the generation-pinned epoch 200 singleton bootstrap."""

import argparse
import fcntl
import grp
import json
import os
from pathlib import Path
import pwd
import stat
import subprocess
import sys
import time
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from restore169_predecessor import REPO, RUNTIME, git, need, quote, read, reference, restore_tool, save
from following_prepare import SEALER, SEALER_SHA


EPOCH = 200
SLOT = 86_397_997
STATE = RUNTIME / "epoch200-singleton-bootstrap-20261203-v1"
STAGING = restore_tool.HOME_FILESYSTEM / ".jetstreamer-private" / STATE.name
PLAN = dict(path=str(STATE / "RESTORE_PLAN.json"),
            sha256="3fe2244df295a19849be66b89580eabd38816a9b4cb4087ce86e743e89067db1")
RESULT = STATE / "BOOTSTRAP_RESTORED.json"
SNAPSHOT_SEAL = dict(path=str(STATE / "SNAPSHOT_DEPLOYMENT_PLAN.json"),
                     sha256="a34181a906edd32d5571453d4d77f07972638f6e66b67efa8e7c5a87720107fc")
SNAPSHOT_DEPLOYMENT = STATE / "singleton-snapshot-v1"
RUNTIME_SECONDS = 480
SEAL_SECONDS = 240


def inputs():
    plan = read(PLAN)
    archive = read(plan["generation_metadata"])
    source = read(plan["qualified_inputs"])
    original = source["bootstrap"]
    manifest = read(plan["preflight"])["manifest"]
    cohort, = manifest["verification_cohorts"]
    bootstrap = cohort["bootstrap"]
    target = STAGING / Path(archive["name"]).name
    need(plan["schema"] == "horizon-epoch200-singleton-bootstrap-restore-plan-v1"
         and (plan["epoch"], plan["slot"], plan["first_recorded_slot"], plan["last_recorded_slot"])
         == (EPOCH, SLOT, 86_400_000, 86_831_999)
         and archive == plan["object"] and source["download"]["metadata"] == plan["generation_metadata"]
         and original["sha256"] == plan["snapshot_sha256"] and original["bytes"] == archive["size"]
         and original["gcs_generation"] == int(archive["generation"])
         and Path(original["path"]).name == target.name
         and plan["staging"] == str(STAGING) and plan["cloud_route"] == restore_tool.CLOUD_ROUTE
         and plan["proposed_runtime_seconds"] == RUNTIME_SECONDS
         and not any(plan[key] for key in ("fit_issued", "restore_started", "replay_admitted",
                                           "publication_authorized")),
         "different epoch 200 singleton restore evidence")
    need((cohort["first_epoch"], cohort["last_epoch"], cohort["publish_through_epoch"]) == (EPOCH, EPOCH, EPOCH)
         and bootstrap["slot"] == SLOT and bootstrap["versioned_uri"] == archive["storage_url"]
         and plan["proposed_charge"] ==
         dict(home=((archive["size"] + 4095) // 4096) * 4096 + (128 << 20), ram=1 << 30, cpu=500_000),
         "different restore charge or missing singleton preflight")
    return plan, archive, target


def seal_snapshot(restored, target, charge):
    acceptance = read(restored)
    size = acceptance["snapshot"]["size"]
    expected = dict(name=target.name, source=str(target), sha256=acceptance["snapshot"]["sha256"])
    plan = read(SNAPSHOT_SEAL)
    need(plan == dict(schema="jetstreamer-sealed-deployment-plan-v1",
                      destination=str(SNAPSHOT_DEPLOYMENT), members=[dict(expected, mode=0o444)]),
         "different singleton snapshot deployment plan")
    if not SNAPSHOT_DEPLOYMENT.exists():
        stamp = time.time_ns()
        unit = f"horizon-200-singleton-seal-{stamp}.service"
        fit = quote(unit, charge, epoch=EPOCH)
        print(json.dumps(fit, sort_keys=True), flush=True)
        need(fit["fits"] and restore_tool.deadline(fit) - time.time() > SEAL_SECONDS + 60,
             "the exact epoch 200 snapshot copy does not fit this fleet window")
        need(reference(SEALER)["sha256"] == SEALER_SHA, "different native deployment sealer")
        save(STATE / f"SNAPSHOT_SEAL_BOOKING_{stamp}.json", dict(
            restore=restored, plan=SNAPSHOT_SEAL, quote=fit, unit=unit,
            exclusive_lock_through_exit=True, replay_admitted=False, publication_authorized=False))
        subprocess.run([
            "/usr/bin/systemd-run", "--quiet", "--wait", "--service-type=exec", f"--unit={unit}",
            "--property=UMask=0022", f"--property=RuntimeMaxSec={SEAL_SECONDS}",
            "--property=MemoryMax=1G", "--property=MemorySwapMax=0", "--property=CPUQuota=50%",
            "--property=ProtectSystem=strict", "--property=ProtectHome=read-only",
            "--property=PrivateNetwork=yes", "--property=NoNewPrivileges=yes",
            f"--property=ReadWritePaths={STATE}", "--", str(SEALER), SNAPSHOT_SEAL["path"],
            "--plan-sha256", SNAPSHOT_SEAL["sha256"], "--self-sha256", SEALER_SHA,
        ], check=True, timeout=SEAL_SECONDS + 35)
    receipt, contents = restore_tool.stable(SNAPSHOT_DEPLOYMENT / "deployment-seal-receipt.json")
    sealed = json.loads(contents)
    member = SNAPSHOT_DEPLOYMENT / target.name
    info = member.lstat()
    need(sealed["destination"] == str(SNAPSHOT_DEPLOYMENT) and sealed["plan_sha256"] == SNAPSHOT_SEAL["sha256"]
         and sealed["sealer_sha256"] == SEALER_SHA
         and sealed["members"] == [dict(expected, bytes=size, mode="0444")]
         and not any(sealed[key] for key in ("replay_launch_authorized", "publication_authorized",
                                           "remote_mutations", "r2_mutations"))
         and stat.S_ISREG(info.st_mode) and (info.st_uid, stat.S_IMODE(info.st_mode), info.st_nlink, info.st_size)
         == (0, 0o444, 1, size), "different sealed snapshot readback")
    return dict(restore=restored, deployment=receipt, snapshot=str(member), replay_admitted=False)


def run(action, plan, archive, target):
    revision, restorer, cloud = restore_tool.checked_operator(restore_tool.SCOPES[72_050_466])
    for source in (Path(__file__), Path(__file__).with_name("restore169_predecessor.py")):
        need(source.read_bytes() == git(REPO, "show", f"{revision}:{source.relative_to(REPO)}"),
             "restore operator differs from published source")
    git(REPO, "merge-base", "--is-ancestor", plan["controller_source"], revision)
    need(plan["restorer"] == restorer, "different sealed downloader")
    charge = plan["proposed_charge"]
    if action == "check":
        return dict(plan=PLAN, revision=revision, generation=archive["generation"],
                    target=str(target), charge=charge, restore_started=False)

    uid = pwd.getpwnam("sol").pw_uid
    gid = grp.getgrnam("horizon").gr_gid
    scope = SimpleNamespace(staging=STAGING, custody=STAGING / "BOOTSTRAP_CUSTODY.json",
                            pricing=SimpleNamespace(BOOT=SLOT))
    stamp = time.time_ns()
    unit = f"horizon-200-singleton-snapshot-{stamp}.service"
    fd = os.open(restore_tool.LOCK, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as lock:
        info = os.fstat(fd)
        need(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_nlink == 1,
             "different shared operation lock")
        fcntl.flock(fd, fcntl.LOCK_EX)
        if action == "quote":
            fit = quote(unit, charge, epoch=EPOCH)
            return dict(plan=PLAN, quote=fit, seconds_remaining=restore_tool.deadline(fit) - time.time())

        prior = reference(RESULT) if RESULT.is_file() else None
        need(action != "seal" or prior, "restore the exact singleton snapshot before sealing it")
        if prior or scope.custody.is_file():
            booking = (read(prior)["booking"] if prior else
                       reference(max(STATE.glob("BOOTSTRAP_BOOKING_*.json"))))
            issued = read(booking)
            need(issued["plan"] == PLAN and issued["archive"] == archive
                 and issued["target"] == str(target) and issued["restorer"] == restorer,
                 "custody is unrelated to the issued singleton restore")
            unit = issued["unit"]
        else:
            fit = quote(unit, charge, epoch=EPOCH)
            print(json.dumps(fit, sort_keys=True), flush=True)
            need(fit["fits"] and restore_tool.deadline(fit) - time.time() > RUNTIME_SECONDS + 105,
                 "the exact epoch 200 restore does not fit this fleet window")
            if not STAGING.exists():
                STAGING.mkdir(mode=0o700)
                os.chown(STAGING, uid, gid)
            restore_tool.private_directory(STAGING, uid, gid)
            need(set(STAGING.iterdir()) <= {target}, "unrelated files in singleton staging")
            booking = save(STATE / f"BOOTSTRAP_BOOKING_{stamp}.json", dict(
                plan=PLAN, archive=archive, target=str(target), quote=fit, revision=revision,
                restorer=restorer, cloud=restore_tool.CLOUD_ROUTE, unit=unit,
                exclusive_lock_through_exit=True, replay_admitted=False, publication_authorized=False))
            restore_tool.fetch(scope, archive, cloud, fit, unit, target, uid, gid,
                               expected_sha256=plan["snapshot_sha256"], runtime_seconds=RUNTIME_SECONDS)
        accepted = restore_tool.accepted(scope, booking, unit, target, archive, uid, epoch=EPOCH)
        need(accepted["snapshot"]["sha256"] == plan["snapshot_sha256"], "different restored snapshot SHA-256")
        result = dict(accepted, plan=PLAN, generation=plan["generation_metadata"], publication_authorized=False)
        if prior:
            need(read(prior) == result, "different prior singleton acceptance")
            return seal_snapshot(prior, target, charge) if action == "seal" else prior
        return save(RESULT, result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "quote", "restore", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact campaign operator")
    os.umask(0o077)
    print(json.dumps(run(args.action, *inputs()), sort_keys=True), flush=True)
