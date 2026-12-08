"""Witness PID1's missing substate for the one immutable ext4 launch receipt."""

import hashlib
import json
import os
from pathlib import Path
import runpy
import sys


STATE = Path("/var/lib/jetstreamer/horizon264-114079612-retained-disk-v1")
OUTPUT = STATE / "cadence-registration-substate-v1.json"
REGISTRATION = {"path": str(STATE / "cadence-registration.json"),
                "sha256": "10b9ba3aaff805e4baee504a15260c5be8125b16f7c28b86bdd9ce57812b8bda"}
WATCHER = {"path": str(STATE / "terminal-watcher.json"),
           "sha256": "4440cc8ba2efb0c88547bff0812b8710e992cf45a5d11eff67ba13971e35b922"}
UNIT = "horizon-qualify-264-114079612-retained-disk-v1.service"
WATCHER_UNIT = "epoch264-114079612-retained-disk-terminal-v1.service"
INVOCATION = "6260484f2b6a42d6bc6323f54654270c"
WATCHER_INVOCATION = "5c53720a5c15411396aeedf2d450ff85"
SCHEMA = "foundation-epoch264-114079612-disk-launch-substate-v1"
OUTPUT_SHA = "842651d7273caa7a81f1c1e83addc569de4f620e2c229cd04b02df382f7a62a4"
HELPER = Path("/var/lib/jetstreamer/horizon212-91635541-private-verification-v1/dispatch-v2.py")
HELPER_SHA = "c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba"


def observed_owner(ops, launch):
    pid = launch["main_pid"]
    expected = dict(Id=UNIT, InvocationID=INVOCATION, ActiveState="active", SubState="running",
                    MainPID=str(pid), LoadState="loaded", NRestarts="0", Result="success",
                    ControlGroup=f"/system.slice/{UNIT}")
    live = ops["props"](UNIT, ",".join(expected))
    assert live == expected
    proc = Path(f"/proc/{pid}")
    start_ticks = int((proc / "stat").read_text().rsplit(")", 1)[1].split()[19])
    assert start_ticks == launch["process_start_ticks"]
    assert (proc / "exe").readlink() == Path(launch["node_path"])
    assert (proc / "cgroup").read_text().strip() == f"0::{live['ControlGroup']}"
    return live


def qualify(ops):
    ref, bound = ops["reference"], ops["bound"]
    launch, watcher = bound(REGISTRATION), bound(WATCHER)
    assert (launch["unit"], launch["invocation_id"]) == (UNIT, INVOCATION)
    assert launch["canonical_epoch_publication_authorized"] is False
    assert launch["evidence"]["units"] == [dict(unit=UNIT, invocation_id=INVOCATION, main_pid=launch["main_pid"],
                                              load_state="loaded", active_state="active", restarts=0, result="success")]
    assert (watcher["unit"], watcher["watcher"]["InvocationID"], watcher["registration"]) == (
        WATCHER_UNIT, WATCHER_INVOCATION, REGISTRATION)
    assert watcher["publication_authorized"] is False
    held = watcher["watcher"]
    assert ops["props"](WATCHER_UNIT, ",".join(held)) == held
    live = observed_owner(ops, launch)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")
    event = json.loads(ops["run"]("journalctl", "-b", "-n", "1", "--no-pager", "-o", "json", "_PID=1",
                                   "_UID=0", f"UNIT={UNIT}", f"INVOCATION_ID={INVOCATION}",
                                   "MESSAGE_ID=39f53479d3a045ac8e11786248231fbf"))
    assert (event["UNIT"], event["INVOCATION_ID"], event["_BOOT_ID"]) == (UNIT, INVOCATION, boot)
    assert ref(REGISTRATION["path"]) == REGISTRATION and ref(WATCHER["path"]) == WATCHER
    assert ops["props"](WATCHER_UNIT, ",".join(held)) == held
    assert observed_owner(ops, launch) == live
    return dict(schema=SCHEMA, registration=REGISTRATION, watcher=WATCHER, manager=live,
                process_start_ticks=launch["process_start_ticks"], boot_id=boot,
                pid1_start_cursor=event["__CURSOR"], publication_authorized=False)


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    info = HELPER.lstat()
    assert HELPER.resolve() == HELPER and info.st_uid == 0 and not info.st_mode & 0o222
    assert hashlib.sha256(HELPER.read_bytes()).hexdigest() == HELPER_SHA
    ops = runpy.run_path(str(HELPER))
    assert sys.argv[1:] in (["qualify"], ["seal"])
    record = qualify(ops)
    payload = json.dumps(record, sort_keys=True, indent=2) + "\n"
    assert hashlib.sha256(payload.encode()).hexdigest() == OUTPUT_SHA
    if sys.argv[1:] == ["seal"]:
        print(json.dumps(ops["publish"](OUTPUT, record), sort_keys=True))
    else:
        print(payload, end="")


if __name__ == "__main__":
    main()
