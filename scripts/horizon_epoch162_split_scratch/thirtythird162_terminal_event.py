"""Collect epoch 162's guarded terminal through slot 70,216,997 after its exact exit."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]
from following_prepare import git, need, read, reference

STATE = Path("/var/lib/jetstreamer/horizon_runtime_data/epoch162-thirtythird-replay-20261202-v1")
UNIT = "horizon-qualify-162-thirtythird-replay-20261202-v1.service"
INVOCATION = "8f46587cefd7409b81545e8a18e2638d"
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
FAILURE = "98e322203f7a4ed290d09fe03c09fe15"
HELD = dict(path=str(STATE / "split-v1/HELD_OWNER.json"),
            sha256="ca7af36c7b3a4d712d6c46e9118e900dd6ba463f1e9171dc488b755bc6fd7129")
GRANT = dict(path=str(STATE / "split-v1/GRANT.json"),
             sha256="d298506fcdeee820e8f56382305874d370d6aad35141b5ddd896fbd93a39b252")
ENROLLMENT = dict(path=str(STATE / "SPLIT162_ENROLLMENT.json"),
                  sha256="f897843b9556ada74f2f7bb504c90f872844dc53dd56a4bed1e64dbfe10c94d9")
INTERFACE = dict(path=str(STATE / "INTERFACE_54_V2.json"),
                 sha256="0ed73f56367a349f4550f6cd362206c490921d6d75854f9f8a089d434d0aa696")
OPERATOR = dict(path=str(STATE / "operator-54-v2/deployment-seal-receipt.json"),
                sha256="f4d9841e5bb588b52ad821b1f15a2eb223017fb418973ac8714b9ae42e44af71")


def checked_route():
    held, grant, enrollment, interface, package = map(read, (HELD, GRANT, ENROLLMENT, INTERFACE, OPERATOR))
    postguard = read(grant["postguard"])
    need(UNIT == held["producer_unit"] == interface["unit"] == postguard["unit"]
         and held["producer_invocation_id"] == grant["iid"] == postguard["held_invocation"] == INVOCATION
         and postguard["enrollment"] == ENROLLMENT and postguard["fits"]
         and grant["held"] == HELD and grant["canonical_publication_authorized"] is False
         and enrollment["interface"] == INTERFACE and enrollment["operator"] == interface["provider"] == OPERATOR
         and (interface["first_slot"], interface["last_slot"]) == (70_210_049, 70_216_997),
         "different guarded epoch 162 invocation or checkpoint endpoint")
    folder = Path(OPERATOR["path"]).parent
    need(Path(package["destination"]) == folder, "different guarded closer package")
    for member in package["members"]:
        path = folder / member["name"]
        need(path.parent == folder and reference(path)["sha256"] == member["sha256"],
             "changed checkpoint operator member " + str(path))
    close = reference(folder / "close.py")
    need(close["sha256"] == "3fb39959e1d65305f5613d92ba337ea302f4bb97c8132e2d49b5d1e5067b761d",
         "different epoch 162 closer")
    return held, close


def exit_event(held):
    matches = ["/usr/bin/journalctl", "--quiet", "--no-pager", "--follow", "--lines=1", "--output=json",
               "_PID=1", "_UID=0", "_BOOT_ID=" + held["boot_id"].replace("-", ""),
               "UNIT=" + UNIT, "INVOCATION_ID=" + INVOCATION,
               "MESSAGE_ID=" + SUCCESS, "MESSAGE_ID=" + FAILURE]
    with subprocess.Popen(matches, stdout=subprocess.PIPE, text=True) as journal:
        try:
            for line in journal.stdout:
                event = json.loads(line)
                identity = (event.get("UNIT"), event.get("INVOCATION_ID"), event.get("_BOOT_ID"))
                if identity == (UNIT, INVOCATION, held["boot_id"].replace("-", "")) and event.get("MESSAGE_ID") in (SUCCESS, FAILURE):
                    return event
        finally:
            journal.terminate()
            journal.wait(timeout=10)
    raise RuntimeError("PID 1 stopped reporting the epoch 162 exit")


def collect(held, close):
    event = exit_event(held)
    cgroup = Path("/sys/fs/cgroup/system.slice") / UNIT
    for _ in range(40):
        output = subprocess.check_output(
            ["/usr/bin/systemctl", "show", "-p", "ActiveState,MainPID,Job", "--", UNIT], text=True, timeout=10)
        status = dict(line.split("=", 1) for line in output.splitlines())
        if status["ActiveState"] in ("inactive", "failed") and status["MainPID"] == "0" and not status["Job"] and not cgroup.exists():
            break
        time.sleep(0.5)
    else:
        raise RuntimeError("epoch 162 producer failed to drain")
    subprocess.run(["/usr/bin/python3", "-IB", close["path"], "close"], check=True, timeout=1800)
    path = reference(STATE / "split-v1/TERMINAL.json")
    terminal = read(path)
    need(terminal["held"] == HELD and terminal["pid1"]["__CURSOR"] == event["__CURSOR"]
         and terminal["pid1"]["MESSAGE_ID"] == event["MESSAGE_ID"],
         "terminal closure belongs to a different producer exit")
    return dict(terminal=path, private_checkpoint_matched=terminal["private_checkpoint_matched"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "collect"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact terminal evidence owner")
    os.umask(0o077)
    source = Path(__file__).resolve()
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    need(source.read_bytes() == git(repo, "show", f"{revision}:{source.relative_to(repo)}"),
         "different terminal event source")
    held, close = checked_route()
    if args.action == "collect":
        git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
        result = collect(held, close)
    else:
        result = dict(revision=revision, unit=UNIT, invocation=INVOCATION, endpoint=70_216_997,
                      pid=held["producer_pid"], held=HELD, grant=GRANT, interface=INTERFACE, close=close)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
