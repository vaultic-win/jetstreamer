"""Capture the exact epoch 170 gate that expired before its guard was armed."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from after_ram170_drain import LOCK, idle_service, properties
from following_prepare import ROOT, need, read, reference, save

BASE = ROOT / "epoch170-from-73868047-ram-20261201-v1"
FIELD = "current_private170_from_73868047"
IID = "a0fffb4f13004d47bb7afdd5bab8e0c3"
FLEET = ROOT / "root234808-live166167170-20261201-v1/ROOT_COMPLETE_OPERATIONAL_FLEET.json"
SCOPE = dict(path=str(BASE / "NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="b39cb8a304a352a415a9bfa22271c48b88d370a162381ede569ddb22f94b1074")
ACTOR = dict(path=str(BASE / "SUCCESSOR_ACTOR.json"),
             sha256="415caad340635c0f731be5be20d1a77673f4e4231e7a9102146b0368f6307964")
START = dict(path=str(BASE / "SUCCESSOR_START_INTENT.json"),
             sha256="330faceb9fb8c71ddf82fbeb59268df5fc7ae2790ea8bf24450dc616e2bb1f01")


def native_drain():
    scope, actor, start = map(read, (SCOPE, ACTOR, START))
    producer, guard, timer = (scope[field] for field in
                              ("expected_producer_unit", "expected_guard_unit", "expected_guard_timer"))
    need(actor["interface"] == start["interface"] == SCOPE and actor["producer_invocation_id"] == IID
         and ACTOR["path"] == scope["actor_path"] and actor["unit"] == start["producer_unit"] == producer
         and read(start["price"])["fits"], "different originally admitted held gate")
    fields = "Id,ActiveState,SubState,Job,InvocationID,MainPID,ControlPID,ControlGroup,Result,ExecMainPID,ExecMainStatus"
    idle_service(producer)
    idle_service(guard)
    manager = properties(producer, fields)
    need(manager["ActiveState"] == "failed" and manager["InvocationID"] == IID
         and manager["Result"] == "exit-code" and manager["ExecMainStatus"] == "1"
         and manager["ExecMainPID"] == str(actor["producer_pid"]), "held gate terminal identity changed")
    guard_state = properties(guard, fields)
    clock = properties(timer, "Id,ActiveState,Job,InvocationID")
    need(all(row["ActiveState"] == "inactive" and not row["InvocationID"] for row in (guard_state, clock))
         and all(not os.path.lexists(scope[key]) for key in ("plan_path", "barrier", "release_path", "enrollment_path"))
         and not any(Path(scope["guard_receipts"]).iterdir()), "gate received a permit or an actual guard")
    run = Path(scope["run"])
    need(all(path.resolve(strict=True) == path and path.stat().st_dev == run.stat().st_dev
             and not any(path.iterdir()) for path in (run / n for n in ("scratch", "private", "tmp")))
         and not any((run / "ledger").glob("epoch-170*.jet*")), "gate left private replay output")
    log = Path(scope["log"])
    info = log.lstat()
    expected = read(scope["namespace"])["report"]["append_log"][:5]
    need(log.resolve(strict=True) == log and info.st_nlink == 1 and stat.S_ISREG(info.st_mode)
         and [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid] == expected
         and info.st_size < 64 << 10, "different held-gate log")
    rows = log.read_text().splitlines()
    prefix = f"epoch 170: invocation {IID} "
    need(rows[0] == prefix + "waiting at most 600 seconds for guard and capacity release"
         and all(row.startswith(prefix + "still waiting for guard and capacity release, ") for row in rows[1:-1])
         and rows[-1] == 'Error: Custom { kind: Other, error: "epoch 170 guard and capacity release expired" }',
         "log does not show an unarmed gate expiry")
    raw = subprocess.check_output([
        "/usr/bin/journalctl", "-q", "--no-pager", "-o", "json",
        "_PID=1", "_UID=0", "_BOOT_ID=" + actor["boot_id"].replace("-", ""),
        "INVOCATION_ID=" + IID, "UNIT=" + producer, "MESSAGE_ID=98e322203f7a4ed290d09fe03c09fe15",
    ], text=True, timeout=20)
    terminal, = map(json.loads, raw.splitlines())
    need(terminal["EXIT_CODE"] == "exited" and terminal["EXIT_STATUS"] == "1", "different PID 1 exit")
    return dict(schema="horizon-170-unarmed-native-drain-v1", owner=ACTOR, scope=SCOPE, start=START,
                log=reference(log), native_terminal=terminal, units=[manager, guard_state, clock],
                permit_absent=True, guard_never_armed=True, native_cgroups_drained=True, resource_credit_bytes=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "capture"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint evidence owner")
    os.umask(0o077)
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        result = native_drain()
        if args.action == "capture":
            pin = reference(FLEET)
            fleet = read(pin)
            row = fleet[FIELD]
            need(fleet["owner"] == "/root" and fleet["all_active_status_reports_authenticated_readback"]
                 and row["phase"] == "terminal" and row["actor_ref"] == ACTOR and row["actor"] == read(ACTOR)
                 and row["interface"] == SCOPE and row["release"] is row["observer_config"] is None
                 and not row["transaction_replay_claimed"] and not row["resource_credit_bytes"]
                 and row["native_terminal"] == result["native_terminal"], "accepted fleet has a different gate terminal")
            result = save(BASE / f"ROOT_UNARMED_DRAIN_{IID}.json", dict(result, fleet=pin))
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
