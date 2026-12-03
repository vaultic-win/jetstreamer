"""Collect epoch 162's registered guarded terminal after its exact exit."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace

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
THIRTYTHIRD = SimpleNamespace(
    state=STATE, unit=UNIT, invocation=INVOCATION, held=HELD, grant=GRANT,
    enrollment=ENROLLMENT, interface=INTERFACE, operator=OPERATOR,
    bounds=(70_210_049, 70_216_997), closer="3fb39959e1d65305f5613d92ba337ea302f4bb97c8132e2d49b5d1e5067b761d",
)
FOLLOWING_STATE = STATE.with_name("epoch162-thirtyfourth-replay-20261203-v1")
THIRTYFOURTH = SimpleNamespace(
    state=FOLLOWING_STATE, unit="horizon-qualify-162-thirtyfourth-replay-20261203-v1.service",
    invocation="995cd40f009b4942a3e3013c48a5d5a0", bounds=(70_216_998, 70_224_185),
    held=dict(path=str(FOLLOWING_STATE / "split-v1/HELD_OWNER.json"),
              sha256="22e9798a1a987bdb6b5d7717f565e438b016286ed85e483f90b2831d78a6ad83"),
    grant=dict(path=str(FOLLOWING_STATE / "split-v1/GRANT.json"),
               sha256="5e8bd752bddeddbbe4ab57933168e238a922c5975f89c306132bb603a1fe3f65"),
    enrollment=dict(path=str(FOLLOWING_STATE / "SPLIT162_ENROLLMENT.json"),
                    sha256="1bbd3d45718e2576fd2121f5c1dfe7b7031cb8543629e9e8dd33b4cff1bd3242"),
    interface=dict(path=str(FOLLOWING_STATE / "INTERFACE_54_V2.json"),
                   sha256="140a32d443f1c1ea34dda3ccef867dfb6c6948b81a160faab595dfc19b2ded70"),
    operator=dict(path=str(FOLLOWING_STATE / "operator-54-v2/deployment-seal-receipt.json"),
                  sha256="c3682444b0f14b5145886e5198e0f9352340dfc52f1e7af11e29cf62ca481734"),
    closer="0e06ef9e812817a4e99e9f8a559434e81278191abf28d626f95b4f104105b1e8",
)


def checked_route(scope=THIRTYTHIRD):
    pins = scope.held, scope.grant, scope.enrollment, scope.interface, scope.operator
    held, grant, enrollment, interface, package = map(read, pins)
    postguard = read(grant["postguard"])
    need(scope.unit == held["producer_unit"] == interface["unit"] == postguard["unit"]
         and held["producer_invocation_id"] == grant["iid"] == postguard["held_invocation"] == scope.invocation
         and postguard["enrollment"] == scope.enrollment and postguard["fits"]
         and grant["held"] == scope.held and grant["canonical_publication_authorized"] is False
         and enrollment["interface"] == scope.interface and enrollment["operator"] == interface["provider"] == scope.operator
         and (interface["first_slot"], interface["last_slot"]) == scope.bounds,
         "different guarded epoch 162 invocation or checkpoint endpoint")
    folder = Path(scope.operator["path"]).parent
    need(Path(package["destination"]) == folder, "different guarded closer package")
    for member in package["members"]:
        path = folder / member["name"]
        need(path.parent == folder and reference(path)["sha256"] == member["sha256"],
             "changed checkpoint operator member " + str(path))
    close = reference(folder / "close.py")
    need(close["sha256"] == scope.closer,
         "different epoch 162 closer")
    return held, close


def exit_event(held, scope=THIRTYTHIRD):
    matches = ["/usr/bin/journalctl", "--quiet", "--no-pager", "--follow", "--lines=1", "--output=json",
               "_PID=1", "_UID=0", "_BOOT_ID=" + held["boot_id"].replace("-", ""),
               "UNIT=" + scope.unit, "INVOCATION_ID=" + scope.invocation,
               "MESSAGE_ID=" + SUCCESS, "MESSAGE_ID=" + FAILURE]
    with subprocess.Popen(matches, stdout=subprocess.PIPE, text=True) as journal:
        try:
            for line in journal.stdout:
                event = json.loads(line)
                identity = (event.get("UNIT"), event.get("INVOCATION_ID"), event.get("_BOOT_ID"))
                if identity == (scope.unit, scope.invocation, held["boot_id"].replace("-", "")) and event.get("MESSAGE_ID") in (SUCCESS, FAILURE):
                    return event
        finally:
            journal.terminate()
            journal.wait(timeout=10)
    raise RuntimeError("PID 1 stopped reporting the epoch 162 exit")


def collect(held, close, scope=THIRTYTHIRD):
    event = exit_event(held, scope)
    cgroup = Path("/sys/fs/cgroup/system.slice") / scope.unit
    for _ in range(40):
        output = subprocess.check_output(
            ["/usr/bin/systemctl", "show", "-p", "ActiveState,MainPID,Job", "--", scope.unit], text=True, timeout=10)
        status = dict(line.split("=", 1) for line in output.splitlines())
        if status["ActiveState"] in ("inactive", "failed") and status["MainPID"] == "0" and not status["Job"] and not cgroup.exists():
            break
        time.sleep(0.5)
    else:
        raise RuntimeError("epoch 162 producer failed to drain")
    subprocess.run(["/usr/bin/python3", "-IB", close["path"], "close"], check=True, timeout=1800)
    path = reference(scope.state / "split-v1/TERMINAL.json")
    terminal = read(path)
    need(terminal["held"] == scope.held and terminal["pid1"]["__CURSOR"] == event["__CURSOR"]
         and terminal["pid1"]["MESSAGE_ID"] == event["MESSAGE_ID"],
         "terminal closure belongs to a different producer exit")
    return dict(terminal=path, private_checkpoint_matched=terminal["private_checkpoint_matched"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "collect"))
    parser.add_argument("--interval", choices=("thirtythird", "thirtyfourth"), default="thirtythird")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact terminal evidence owner")
    os.umask(0o077)
    source = Path(__file__).resolve()
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    need(source.read_bytes() == git(repo, "show", f"{revision}:{source.relative_to(repo)}"),
         "different terminal event source")
    scope = THIRTYFOURTH if args.interval == "thirtyfourth" else THIRTYTHIRD
    held, close = checked_route(scope)
    if args.action == "collect":
        git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
        result = collect(held, close, scope)
    else:
        result = dict(revision=revision, unit=scope.unit, invocation=scope.invocation, endpoint=scope.bounds[1],
                      pid=held["producer_pid"], held=scope.held, grant=scope.grant, interface=scope.interface, close=close)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
