"""Recover the saved Anza sample after a bounded PID 1 property read timed out."""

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
sys.path[:0] = [str(HERE), *(str(HERE.parent / name) for name in (
    "horizon_epoch162_split_scratch", "horizon_epoch170_checkpoint_suffix", "horizon_epoch169_hourly_retry",
))]
from checkpoint169_turnover import latest_fleet, member_values, sealed_values
from derive143_bootstrap_retry import read_package
from following_prepare import git, need, reference, read, save, seal
from qualify_adjacent_hourly170 import overlay
from stage_adjacent_hourly170 import persist_members
from stage_next_hourly170_cadence import lift

RUNTIME = Path("/var/lib/jetstreamer/horizon_runtime_data")
ROOT = RUNTIME / "survivor172-cadence-20261122-v1"
STATE = RUNTIME / "checkpoint162-manager-timeout-20261202-v1"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
WRITER = "horizon-archive-status-cadence-after172-20261120-v1.service"

OWNER = ROOT / "FAILED166_CADENCE_V202_ACTIVE.json"
FAILED_UNIT = "horizon-qualify-162-twelfth-replay-20261130-v1.service"
SAMPLED_AT = "2026-12-02T19:48:08Z"

def once(text, before, after):
    need(text.count(before) == 1, "different writer source at " + before[:65])
    return text.replace(before, after, 1)


def journal(*matches):
    return list(map(json.loads, subprocess.check_output(
        ["/usr/bin/journalctl", "-b", "-q", "--no-pager", "-o", "json", *matches], timeout=15).splitlines()))


def failure():
    owner = reference(OWNER)
    old = read(owner)["new"]
    state = subprocess.check_output(
        ["/usr/bin/systemctl", "show", WRITER,
         "-pActiveState,MainPID,ControlPID,ControlGroup,Job,Result"], text=True, timeout=20)
    props = dict(line.split("=", 1) for line in state.splitlines())
    need(old["unit"] == WRITER and props == dict(
        ActiveState="failed", MainPID="0", ControlPID="0", ControlGroup="", Job="", Result="exit-code"),
        "the original writer has not drained")
    event, = journal("_PID=1", "_UID=0", "UNIT=" + WRITER, "INVOCATION_ID=" + old["invocation_id"],
                     "MESSAGE_ID=98e322203f7a4ed290d09fe03c09fe15")
    prefix = f"subprocess.TimeoutExpired: Command '['/usr/bin/systemctl', 'show', '{FAILED_UNIT}',"
    exception, = (row for row in journal("_PID=" + str(old["pid"]),
                    "_SYSTEMD_INVOCATION_ID=" + old["invocation_id"])
                   if row.get("MESSAGE", "").startswith(prefix) and row["MESSAGE"].endswith("timed out after 12 seconds"))
    need(event["EXIT_CODE"] == "exited" and event["EXIT_STATUS"] == "1"
         and event["_BOOT_ID"] == exception["_BOOT_ID"]
         and int(exception["__REALTIME_TIMESTAMP"]) <= int(event["__REALTIME_TIMESTAMP"]),
         "different native manager timeout")
    head = latest_fleet()
    document = read(head)
    config = read(document["sole_next_observer"])
    sample = reference(Path(config["output"]))
    need(read(sample)["recorded_at_utc"] == config["not_before_utc"] == SAMPLED_AT,
         "different completed cadence sample")
    return dict(owner=owner, fleet=head, sample=sample, exit=event, exception=exception)


def read_manager_with_retry(reader, unit):
    for attempt in range(3):
        try:
            return reader(unit)
        except subprocess.TimeoutExpired as error:
            if attempt == 2 or error.cmd[:3] != ["/usr/bin/systemctl", "show", unit]:
                raise


def derive(revision, stopped, binding):
    active = read(stopped["owner"])
    ready = read(active["ready"])
    old = Path(ready["package"]["path"]).parent
    new = old.with_name("tools-cold168-retry5-failed166-v203-entry146")
    inherited = read_package(old, ready["package"]["sha256"])
    files = {name: entry for name, entry in inherited.items() if name != "SHA256SUMS"}

    def add(name, text):
        compile(text, name, "exec")
        files[name] = text.encode(), inherited.get(name, (None, 0o444))[1]

    add("status_cycle.py", lift(files["status_cycle.py"][0].decode(), 202, 203))
    status = files["twelfth162_status.py"][0].decode()
    # The imported layout stays sealed. Retry its exact read-only PID 1 call.
    from inspect import getsource
    status = once(status, "def current(fleet):\n    l = api()\n    props = l.manager(l.UNIT)",
        getsource(read_manager_with_retry) + "\n\ndef current(fleet):\n    l = api()\n    props = read_manager_with_retry(l.manager, l.UNIT)")
    add("twelfth162_status.py", status)
    transition = (HERE / "transition.py.in").read_text()
    for name, value in (("OWNER", stopped["owner"]), ("PACKAGE", ready["package"]),
                        ("READY", active["ready"]), ("RECOVERY", binding)):
        transition = once(transition, name + " = None", name + " = " + repr(value))
    add("transition_v203.py", transition)

    cutover = re.sub(r"(cutover|[vV])(201|202)(?!\d)", lambda match: match[1] + str(int(match[2])+1),
                     files["cutover202.py"][0].decode())
    ancestor = read(read(ready["old_owner"])["ready"])["package"]
    cutover = once(cutover, ancestor["sha256"], ready["package"]["sha256"])
    cutover = once(cutover, ready["old_owner"]["sha256"], stopped["owner"]["sha256"])
    cutover = once(cutover, 'proposed["bridge169_fleet_recovery"]', 'proposed["manager_timeout_recovery"]')
    cutover = once(cutover, "    still_old = old_process(old)",
        '    need(not old_process(old), "the failed writer must be drained before recovery")\n    still_old = False')
    add("cutover203.py", cutover)
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        text = files[name][0].decode()
        anchor = repr(old.name) + ")"
        need(anchor in text, "could not extend writer path lineage: " + name)
        add(name, text.replace(anchor, repr(old.name) + ", " + repr(new.name) + ")"))
    source = json.loads(files["SOURCE.json"][0])
    source.update(source_commit=revision, preceding_writer=stopped["owner"],
                  preceding_package=ready["package"], manager_timeout_recovery=binding)
    files["SOURCE.json"] = (json.dumps(source, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return old, new, files


def stage(old, new, files, scratch, stopped):
    scratch.mkdir(mode=0o700)
    members = persist_members(scratch / "members", files, old)
    pin = seal(new, members, scratch / "PLAN.json")
    need(sealed_values(pin) == member_values(files), "different sealed writer files")
    head = stopped["fleet"]
    proposal = json.loads(subprocess.check_output(
        [sys.executable, "-IB", str(new / "status_cycle.py"), "--check-v203-handoff",
         head["path"], head["sha256"]], timeout=210))
    need(proposal["package"] == pin and proposal["old_owner"] == stopped["owner"]
         and proposal["completed_sample"] == stopped["sample"], "recovery lost the completed observation")
    return pin, proposal


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("fixture", "issue"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the failed writer's evidence owner")
    os.umask(0o077)
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    source = (Path(__file__), HERE / "transition.py.in")
    need(all(git(repo, "show", f"{revision}:{path.relative_to(repo)}") == path.read_bytes() for path in source),
         "different recovery source from account-updates")

    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        STATE.mkdir(exist_ok=True, mode=0o700)
        stopped = failure()
        recovery = STATE / "RECOVERY.json"
        if recovery.exists():
            binding = reference(recovery)
            need(read(binding) == stopped, "the saved writer failure changed")
        else:
            binding = save(recovery, stopped)
        qualification = STATE / f"QUALIFICATION_{revision}.json"
        old, new, files = derive(revision, stopped, binding)
        members_hash = sha256(json.dumps(member_values(files), sort_keys=True).encode()).hexdigest()
        if args.mode == "fixture":
            need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use private mounts")
            subprocess.run(["mount", "--make-rprivate", "/"], check=True)
            subprocess.run(["mount", "-t", "tmpfs", "-o", "size=96M,noswap,mode=0700", "tmpfs", "/tmp"], check=True)
            overlay(Path("/tmp"), ROOT)
            _, proposal = stage(old, new, files, Path("/tmp") / "staging", stopped)
            result = save(qualification, dict(source=revision, recovery=binding,
                          members_sha256=members_hash, proposal=proposal, production_started=False))
        else:
            qualified = read(reference(qualification))
            need(qualified["source"] == revision and qualified["recovery"] == binding
                 and qualified["members_sha256"] == members_hash, "different isolated writer qualification")
            pin, proposal = stage(old, new, files, STATE / "staging", stopped)
            need(proposal == dict(qualified["proposal"], package=pin), "live handoff differs from the fixture")
            result = save(STATE / "READY.json", proposal)
        print(json.dumps(result), flush=True)
