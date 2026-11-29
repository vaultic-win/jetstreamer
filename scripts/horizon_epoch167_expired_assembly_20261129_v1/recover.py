"""Recover one completed fleet observation after the 167 estimate expired."""

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / name) for name in (
    "horizon_epoch162_split_scratch", "horizon_epoch170_checkpoint_suffix",
    "horizon_epoch169_hourly_retry",
)]
from checkpoint169_turnover import latest_fleet, member_values, sealed_values
from derive143_bootstrap_retry import read_package
from following_prepare import reference, read, save, seal
from qualify_adjacent_hourly170 import overlay
from stage_adjacent_hourly170 import persist_members
from stage_next_hourly170_cadence import lift

RUNTIME = Path("/var/lib/jetstreamer/horizon_runtime_data")
ROOT = RUNTIME / "survivor172-cadence-20261122-v1"
STATE = RUNTIME / "epoch167-expired-assembly-20261129-v1"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
WRITER = "horizon-archive-status-cadence-after172-20261120-v1.service"
HEAD = {"path": str(RUNTIME / "root184808-live166167170-20261129-v1/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
        "sha256": "e1ee9a596e2f3c8ef8d2db27c0eaf912b8e10311af03c761864b7478b8dc1e1b"}
OWNER = {"path": str(ROOT / "FAILED166_CADENCE_V101_ACTIVE.json"),
         "sha256": "71fc82bf1604a8c60ce61b1347c87996f483b4c66027af8208c2be6ddd2690df"}
EXPIRED = "delivery estimate elapsed; bind current verification or delivery owner"


def once(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after, 1)


def journal(*matches):
    cmd = ["/usr/bin/journalctl", "-b", "-q", "--no-pager", "-o", "json", *matches]
    return list(map(json.loads, subprocess.check_output(cmd, timeout=15).splitlines()))


def failed_owner():
    old = read(OWNER)["new"]
    assert old["unit"] == WRITER
    state = subprocess.check_output(
        ["/usr/bin/systemctl", "show", WRITER, "-p", "ActiveState", "-p", "MainPID",
         "-p", "ControlPID", "-p", "ControlGroup", "-p", "Job", "-p", "Result"], text=True)
    props = dict(row.split("=", 1) for row in state.strip().splitlines())
    assert props == dict(ActiveState="failed", MainPID="0", ControlPID="0", ControlGroup="",
                         Job="", Result="exit-code"), props
    event, = journal("_PID=1", "_UID=0", "UNIT=" + WRITER, "INVOCATION_ID=" + old["invocation_id"],
                     "MESSAGE_ID=98e322203f7a4ed290d09fe03c09fe15")
    assert event["EXIT_CODE"] == "exited" and event["EXIT_STATUS"] == "1"
    report, = journal("_PID=" + str(old["pid"]), "_SYSTEMD_INVOCATION_ID=" + old["invocation_id"],
                      "MESSAGE=ValueError: " + EXPIRED)
    assert report["_BOOT_ID"] == event["_BOOT_ID"] and int(report["__REALTIME_TIMESTAMP"]) <= int(event["__REALTIME_TIMESTAMP"])
    assert HEAD == latest_fleet()
    fleet = read(HEAD)
    sample = reference(RUNTIME / "sample-root191808-live166167170-20261129-v1.json")
    assert read(sample)["cadence"]["configured_not_before_utc"] == "2026-11-29T19:18:08Z"
    assert read(fleet["sole_next_observer"])["output"] == sample["path"]
    return dict(owner=OWNER, fleet=HEAD, sample=sample, exit=event, exception=report)


def derive(current, revision, recovery):
    active = read(OWNER)
    ready = read(active["ready"])
    old = Path(ready["package"]["path"]).parent
    new = old.with_name("tools-cold168-retry5-failed166-v102-entry146")
    inherited = read_package(old, ready["package"]["sha256"])
    files = {name: record for name, record in inherited.items() if name != "SHA256SUMS"}

    def write(name, text):
        compile(text, name, "exec")
        files[name] = (text.encode(), inherited.get(name, (None, 0o444))[1])

    def body(name):
        return files[name][0].decode()

    forecast = once(body("assembly_forecast.py"), "def require(ok, reason):",
                    "class TerminalEstimateElapsed(ValueError):\n    pass\n\n\ndef require(ok, reason):")
    line = '    require(remaining > 0, "delivery estimate elapsed; bind current verification or delivery owner")'
    forecast = once(forecast, line, "    if terminal and remaining <= 0:\n"
                                  "        raise TerminalEstimateElapsed(" + repr(EXPIRED) + ")\n" + line)
    write("assembly_forecast.py", forecast)

    cycle = lift(body("status_cycle.py"), 101, 102)
    line = "            after,extra=assembly_cadence.forecast(c,original,old,cold167_status.TERMINAL_FIELD)"
    cycle = once(cycle, line, "            try:\n    " + line + "\n"
                             "            except assembly_forecast.TerminalEstimateElapsed:\n"
                             "                return\n")
    write("status_cycle.py", cycle)

    transition = (HERE / "transition.py.in").read_text()
    for key, value in (("V101_OWNER", OWNER), ("V101_READY", active["ready"]),
                       ("V101_PACKAGE", ready["package"]), ("RECOVERY", recovery)):
        transition = once(transition, key + " = None", key + " = " + repr(value))
    write("transition_v102.py", transition)

    cutover = re.sub(r"(cutover|[vV])(100|101)(?!\d)", lambda match: match[1] + str(int(match[2]) + 1),
                     body("cutover101.py"))
    prior = read(read(ready["old_owner"])["ready"])["package"]
    cutover = once(cutover, prior["sha256"], ready["package"]["sha256"])
    cutover = once(cutover, ready["old_owner"]["sha256"], OWNER["sha256"])
    start, stop = cutover.index("def recover_stopped("), cutover.index("def cutover(")
    cutover = cutover[:start] + (HERE / "stopped_writer.py.in").read_text() + "\n\n" + cutover[stop:]
    write("cutover102.py", cutover)

    for name, count in (("full170_status.py", 1), ("cold170_status.py", 5), ("joint168_status.py", 3)):
        anchor = repr(old.name) + ")"
        text = body(name)
        assert text.count(anchor) == count, name
        write(name, text.replace(anchor, repr(old.name) + ", " + repr(new.name) + ")"))
    files["SOURCE.json"] = ((json.dumps(dict(source_commit=revision, previous_writer=OWNER,
        previous_package=ready["package"], price=current, expired167_recovery=recovery),
        sort_keys=True, indent=2) + "\n").encode(), 0o444)
    return old, new, files


def stage(old, new, files, scratch):
    scratch.mkdir(mode=0o700, exist_ok=True)
    plan = scratch / "PLAN.json"
    paths = persist_members(scratch / "members", files, old)
    pin = seal(new, paths, plan)
    assert sealed_values(pin) == member_values(files)
    command = ["/usr/bin/python3", "-IB", str(new / "status_cycle.py"),
               "--check-v102-handoff", HEAD["path"], HEAD["sha256"]]
    ready = json.loads(subprocess.check_output(command, timeout=90))
    assert ready["package"] == pin and ready["old_owner"] == OWNER
    return pin, ready


def check_estimate(old, new):
    sample = read(HEAD)
    ref = sample["complete_active_status_receipts"]["167"]
    cmd = """
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import assembly_forecast as model
from hashlib import sha256
path = model.STATE / 'FORECAST_SAMPLE_1795979888.json'
assert path.is_file()
try:
    model.forecast('2026-11-29T19:18:08Z', dict(path=sys.argv[1],sha256=sys.argv[2]), dict(path=str(path),sha256=sha256(path.read_bytes()).hexdigest()))
except ValueError as e:
    assert str(e) == 'delivery estimate elapsed; bind current verification or delivery owner'
    assert type(e).__name__ == sys.argv[3], type(e).__name__
else:
    raise AssertionError('expected an expired verified terminal estimate')
"""
    for directory, expected in ((old, "ValueError"), (new, "TerminalEstimateElapsed")):
        subprocess.run(["/usr/bin/python3", "-IB", "-c", cmd, ref["path"], ref["sha256"], expected],
                       cwd=directory, check=True, timeout=40)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("fixture", "issue"))
    args = parser.parse_args()
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    repo = HERE.parents[1]
    git = ["/usr/bin/git", "-c", "safe.directory=" + str(repo), "-C", str(repo)]
    revision = subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip()
    subprocess.run(git + ["merge-base", "--is-ancestor", revision, "origin/account-updates"], check=True)
    for path in HERE.iterdir():
        assert subprocess.check_output(git + ["show", revision + ":" + str(path.relative_to(repo))]) == path.read_bytes()

    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        STATE.mkdir(exist_ok=True, mode=0o700)
        failure = failed_owner()
        path = STATE / "RECOVERY.json"
        if path.exists():
            recovery = reference(path)
            assert read(recovery) == failure
        else:
            recovery = save(path, failure)
        price = reference(RUNTIME / "epoch162-first-hourly-completion-20261127-v2/issued-price-v70/deployment-seal-receipt.json")
        assert price["sha256"] == "00c6497ba6fecddde1fe540e13ffa3dd8832078dd893431c10346ed57eed1d38"
        old, new, files = derive(price, revision, recovery)
        expected = sha256(json.dumps(member_values(files), sort_keys=True).encode()).hexdigest()
        if args.mode == "fixture":
            assert not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt")
            subprocess.run(["mount", "-t", "tmpfs", "-o", "size=96M,noswap,mode=0700", "tmpfs", "/tmp"], check=True)
            overlay(Path("/tmp"), ROOT)
            pin, ready = stage(old, new, files, Path("/tmp") / "staging")
            assert ready["completed_sample"] == failure["sample"] and ready["expired167_recovery"] == recovery
            check_estimate(old, new)
            receipt = save(STATE / "QUALIFICATION.json", dict(recovery=recovery, source=revision,
                members_sha256=expected, handoff=ready, no_writes_attempted=True, production_started=False))
        else:
            qualified = read(reference(STATE / "QUALIFICATION.json"))
            assert qualified["source"] == revision and qualified["recovery"] == recovery
            assert qualified["members_sha256"] == expected and not qualified["production_started"]
            pin, ready = stage(old, new, files, STATE / "staging")
            assert ready == dict(qualified["handoff"], package=pin)
            receipt = save(STATE / "READY.json", ready)
        print(json.dumps(receipt), flush=True)


if __name__ == "__main__":
    main()
