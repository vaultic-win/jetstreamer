"""Restore either signed epoch 169 predecessor snapshot for private replay repair."""

import argparse
import fcntl
import grp
import json
import os
from pathlib import Path
import pwd
import stat
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]

import capture_enrollment as capture
import next166_bootstrap as restore_tool
from following_prepare import git, need, read, reference, save

REPO = HERE.parents[1]
RUNTIME = Path("/var/lib/jetstreamer/horizon_runtime_data")
HOME = restore_tool.HOME_FILESYSTEM
STATE = RUNTIME / "epoch169-predecessor-checkpoint-replay-preview-20261203-v1"
PREVIEW = {
    "path": str(STATE / "PREDECESSOR_REPLAY_PREVIEW.json"),
    "sha256": "973ce639efd0f342e6541f4cb13fcec182bab80cac6fd69ec4ee1f27041a1116",
}
BOUNDS = {
    73_177_185: (73_184_041, "1634787422161612"),
    73_224_757: (73_231_504, "1634787432633552"),
}
MIB = 1 << 20


def inputs(slot):
    preview = read(PREVIEW)
    need(preview["schema"] == "horizon-epoch169-predecessor-checkpoint-replay-preview-v1"
         and preview["epoch"] == 169 and not any(preview[key] for key in
             ("assembly_authorized", "publication_authorized", "replay_admitted")),
         "different private epoch 169 predecessor preview")
    interval, = (item for item in preview["intervals"] if item["bootstrap_slot"] == slot)
    data = read(interval["bootstrap_generation"])
    vote = read(interval["bootstrap_vote"])
    read(vote["native_decode"])
    last, generation = BOUNDS[slot]
    filename = Path(data["name"]).name
    need((interval["first_replay_slot"], interval["terminal_slot"], interval["positions"])
         == (slot + 1, last, last - slot)
         and data["generation"] == generation and type(data["size"]) is int and data["size"] > 0
         and filename == f"snapshot-{slot}-{interval['bootstrap_accounts_hash']}.tar.zst"
         and vote["slot"] == slot and isinstance(vote["bank_hash"], str) and vote["bank_hash"],
         "different signed predecessor interval or GCS generation")
    charge = dict(home=((data["size"] + 4095) // 4096) * 4096 + 128 * MIB,
                  ram=1024 * MIB, cpu=500_000)
    return interval, data, filename, charge


def quote(unit, charge, *, epoch=169):
    parents, fleet = capture.parents(), capture.latest_fleet()
    current = read(fleet)
    inventory = current["authenticated_inventory"]
    entry, = (row for row in read(inventory)["entries"] if row["epoch"] == epoch)
    need(current["all_active_status_reports_authenticated_readback"] and entry["state"] == "missing",
         f"epoch {epoch} is outside the authenticated missing inventory")
    roster, disk = capture.census(parents)
    guards = capture.periodic_guards(disk, None, "projection")
    cpu = capture.cpu_headroom(roster, candidate_unit=unit, candidate_micros=charge["cpu"])
    limits = capture.stable_cpu_owners(cpu["native_caps"], guards)
    for name, guard in guards.items():
        accounted = cpu["native_caps"].get(name, (0, 0))[1]
        cpu["guarded_and_prepared_micros"] += guard["quota"] - accounted
    home, ram = capture.sys_availability()
    margins, floor = capture.margins(roster, disk, cpu, charge, False, producer=unit,
                                     available_home=home, available_ram=ram)
    need(fleet == roster["fleet"] == capture.latest_fleet() and parents == capture.parents()
         and not roster["resource_credit_bytes"]
         and capture.periodic_guards(disk, None, "projection") == guards
         and capture.stable_cpu_owners(capture.native_limits(), guards) == limits,
         f"the guarded roster changed during the epoch {epoch} restore quote")
    return dict(fleet=fleet, inventory=inventory, provider=parents[0], writer=parents[1],
                margins=margins, protected_raw_floor_bytes=floor, charge=charge, guards=guards,
                fits=min(margins.values()) >= 0, resource_credit_bytes=0)


def run_restore(slot, interval, archive, filename, charge):
    revision, tool, cloud = restore_tool.checked_operator(restore_tool.SCOPES[72_050_466])
    relative = Path(__file__).resolve().relative_to(REPO)
    need(Path(__file__).read_bytes() == git(REPO, "show", f"{revision}:{relative}"),
         "restore operator differs from published source")
    uid, gid = pwd.getpwnam("sol").pw_uid, grp.getgrnam("horizon").gr_gid
    staging = HOME / ".jetstreamer-private" / f"epoch169-predecessor-snapshot-{slot}-20261203-v1"
    scope = SimpleNamespace(staging=staging, custody=staging / "BOOTSTRAP_CUSTODY.json",
                            pricing=SimpleNamespace(BOOT=slot))
    target = staging / filename
    result = STATE / f"BOOTSTRAP_RESTORED_{slot}.json"
    lock_path = restore_tool.LOCK
    fd = os.open(lock_path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as lock:
        info = os.fstat(fd)
        need(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_nlink == 1,
             "different shared operation lock")
        fcntl.flock(fd, fcntl.LOCK_EX)
        if result.is_file():
            pin = reference(result)
            old = read(pin)
            need(old["preview"] == PREVIEW and old["generation"] == interval["bootstrap_generation"]
                 and old["slot"] == slot and old["custody"] == reference(scope.custody)
                 and old["path"] == str(target) and not old["replay_admitted"],
                 "different prior restore acceptance")
            restore_tool.accepted(scope, old["booking"], old["unit"], target, archive, uid, epoch=169)
            return pin

        prefix = f"BOOTSTRAP_BOOKING_{slot}_"
        if scope.custody.is_file():
            booking = reference(max(STATE.glob(prefix + "*.json")))
            previous = read(booking)
            need(previous["preview"] == PREVIEW and previous["archive"] == archive
                 and previous["target"] == str(target) and previous["restorer"] == tool,
                 "custody is unrelated to the issued restore")
            unit = previous["unit"]
        else:
            stamp = time.time_ns()
            unit = f"horizon-169-predecessor-{slot}-bootstrap-{stamp}.service"
            fit = quote(unit, charge)
            print(json.dumps(fit, sort_keys=True), flush=True)
            need(fit["fits"] and restore_tool.deadline(fit) - time.time() > 345,
                 "the exact epoch 169 restore does not fit this fleet window")
            if not staging.exists():
                staging.mkdir(mode=0o700)
                os.chown(staging, uid, gid)
            restore_tool.private_directory(staging, uid, gid)
            need(set(staging.iterdir()) <= {target}, "unrelated files in snapshot staging")
            booking = save(STATE / (prefix + str(stamp) + ".json"), dict(
                preview=PREVIEW, archive=archive, target=str(target), quote=fit, revision=revision,
                restorer=tool, cloud=restore_tool.CLOUD_ROUTE, unit=unit, exclusive_lock_through_exit=True,
                replay_admitted=False, publication_authorized=False))
            restore_tool.fetch(scope, archive, cloud, fit, unit, target, uid, gid)
        accepted = restore_tool.accepted(scope, booking, unit, target, archive, uid, epoch=169)
        return save(result, dict(accepted, preview=PREVIEW, generation=interval["bootstrap_generation"],
                                 signed_vote=interval["bootstrap_vote"], publication_authorized=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "restore"))
    parser.add_argument("slot", type=int, choices=BOUNDS)
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact campaign operator")
    os.umask(0o077)
    interval, archive, name, charge = inputs(args.slot)
    result = (dict(slot=args.slot, generation=archive["generation"], bytes=archive["size"],
                   target=name, charge=charge, archive=interval["bootstrap_generation"], restore_started=False)
              if args.action == "check" else run_restore(args.slot, interval, archive, name, charge))
    print(json.dumps(result, sort_keys=True), flush=True)
