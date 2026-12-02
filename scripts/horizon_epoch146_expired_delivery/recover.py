"""Qualify and recover the stopped writer with its completed native sample."""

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
from full146_terminal_forecast import EXPIRED
from qualify_adjacent_hourly170 import overlay
from stage_adjacent_hourly170 import persist_members
from stage_next_hourly170_cadence import lift

RUNTIME = Path("/var/lib/jetstreamer/horizon_runtime_data")
ROOT = RUNTIME / "survivor172-cadence-20261122-v1"
STATE = RUNTIME / "epoch146-expired-delivery-20261202-v1"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
WRITER = "horizon-archive-status-cadence-after172-20261120-v1.service"
OWNER = ROOT / "FAILED166_CADENCE_V192_ACTIVE.json"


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
         "-pActiveState,MainPID,ControlPID,ControlGroup,Job,Result"], text=True, timeout=12)
    props = dict(row.split("=", 1) for row in state.splitlines())
    need(old["unit"] == WRITER and props == dict(
        ActiveState="failed", MainPID="0", ControlPID="0", ControlGroup="", Job="", Result="exit-code"),
        "the original writer has not drained")
    event, = journal("_PID=1", "_UID=0", "UNIT=" + WRITER, "INVOCATION_ID=" + old["invocation_id"],
                     "MESSAGE_ID=98e322203f7a4ed290d09fe03c09fe15")
    exception, = journal("_PID=" + str(old["pid"]), "_SYSTEMD_INVOCATION_ID=" + old["invocation_id"],
                         "MESSAGE=ValueError: " + EXPIRED)
    need(event["EXIT_CODE"] == "exited" and event["EXIT_STATUS"] == "1"
         and event["_BOOT_ID"] == exception["_BOOT_ID"]
         and int(exception["__REALTIME_TIMESTAMP"]) <= int(event["__REALTIME_TIMESTAMP"]),
         "different expiry failure")
    head = latest_fleet()
    document = read(head)
    config = read(document["sole_next_observer"])
    sample = reference(Path(config["output"]))
    need(read(sample)["recorded_at_utc"] == config["not_before_utc"]
         and config["not_before_utc"] == "2026-12-02T11:18:08Z",
         "different completed cadence sample")
    return dict(owner=owner, fleet=head, sample=sample, exit=event, exception=exception)


def derive(revision, stopped, binding):
    active = read(stopped["owner"])
    ready = read(active["ready"])
    old = Path(ready["package"]["path"]).parent
    new = old.with_name("tools-cold168-retry5-failed166-v193-entry146")
    inherited = read_package(old, ready["package"]["sha256"])
    files = {name: record for name, record in inherited.items() if name != "SHA256SUMS"}

    def add(name, text):
        compile(text, name, "exec")
        files[name] = text.encode(), inherited.get(name, (None, 0o444))[1]

    cycle = lift(files["status_cycle.py"][0].decode(), 192, 193)
    line = """            after,extra=full146_status.forecast(c,prior,old,delivery_eta.estimate,
                                                status.observed_archive)"""
    replacement = """            if FAILED166_VERSION >= 193:
                from full146_terminal_forecast import forecast
                after,extra=forecast(full146_status.forecast, c, prior, old, delivery_eta.estimate,
                                     status.observed_archive)
            else:
""" + "\n".join("    " + row for row in line.splitlines())
    add("status_cycle.py", once(cycle, line, replacement))
    add("full146_terminal_forecast.py", (HERE / "full146_terminal_forecast.py").read_text())

    transition = (HERE / "transition.py.in").read_text()
    for name, value in (("OWNER", stopped["owner"]), ("PACKAGE", ready["package"]),
                        ("READY", active["ready"]), ("RECOVERY", binding)):
        transition = once(transition, name + " = None", name + " = " + repr(value))
    add("transition_v193.py", transition)

    cutover = re.sub(r"(cutover|[vV])(191|192)(?!\d)", lambda match: match[1] + str(int(match[2]) + 1),
                     files["cutover192.py"][0].decode())
    prior = read(read(ready["old_owner"])["ready"])["package"]
    cutover = once(cutover, prior["sha256"], ready["package"]["sha256"])
    cutover = once(cutover, ready["old_owner"]["sha256"], stopped["owner"]["sha256"])
    for lane in ("capture", "assembly"):
        cutover = once(cutover, f'    need(still_old, "use the current stopped-writer recovery before {lane} cutover")\n', "")
    recovered = (HERE.parent / "horizon_epoch167_expired_assembly_20261129_v1/stopped_writer.py.in").read_text()
    recovered = recovered.replace("expired167_recovery", "expired146_recovery").replace("V101", "V192").replace("V102", "V193")
    cutover = cutover[:cutover.index("def recover_stopped(")] + recovered + "\n\n" + cutover[cutover.index("def cutover("):]
    add("cutover193.py", cutover)
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        text = files[name][0].decode()
        end = repr(old.name) + ")"
        need(end in text, "could not extend writer path lineage: " + name)
        add(name, text.replace(end, repr(old.name) + ", " + repr(new.name) + ")"))
    source = json.loads(files["SOURCE.json"][0])
    source.update(source_commit=revision, preceding_writer=stopped["owner"],
                  preceding_package=ready["package"], expired146_recovery=binding)
    files["SOURCE.json"] = (json.dumps(source, sort_keys=True, indent=2) + "\n").encode(), 0o444
    return old, new, files


def stage(old, new, files, scratch, stopped):
    scratch.mkdir(mode=0o700)
    members = persist_members(scratch / "members", files, old)
    pin = seal(new, members, scratch / "PLAN.json")
    need(sealed_values(pin) == member_values(files), "different sealed writer files")
    head = stopped["fleet"]
    proposal = json.loads(subprocess.check_output(
        ["/usr/bin/python3", "-IB", str(new / "status_cycle.py"), "--check-v193-handoff",
         head["path"], head["sha256"]], timeout=150))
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
    source = (*HERE.iterdir(), HERE.parent / "horizon_epoch167_expired_assembly_20261129_v1/stopped_writer.py.in")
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
