"""Recover the original 11:48 observation after the epoch 169 retry census failure."""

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
import ast

RUNTIME = Path("/var/lib/jetstreamer/horizon_runtime_data")
ROOT = RUNTIME / "survivor172-cadence-20261122-v1"
STATE = RUNTIME / "epoch169-retry-cadence-recovery-20261203-v1"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
WRITER = "horizon-archive-status-cadence-after172-20261120-v1.service"

OWNER = ROOT / "FAILED166_CADENCE_V222_ACTIVE.json"
SAMPLED_AT = "2026-12-03T11:48:08Z"
FAILURE = "ValueError: short epoch 169 retry owner changed during observation"
OBSERVER = "horizon-observer-root114808-live166167170-20261203-v1.service"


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
    exception, = (row for row in journal("_PID=" + str(old["pid"]),
                    "_SYSTEMD_INVOCATION_ID=" + old["invocation_id"])
                   if row.get("MESSAGE") == FAILURE)
    observer, = journal("_PID=1", "_UID=0", "UNIT=" + OBSERVER,
                        "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448")
    need(event["EXIT_CODE"] == "exited" and event["EXIT_STATUS"] == "1"
         and event["_BOOT_ID"] == exception["_BOOT_ID"] == observer["_BOOT_ID"]
         and int(observer["__REALTIME_TIMESTAMP"]) < int(exception["__REALTIME_TIMESTAMP"]) <= int(event["__REALTIME_TIMESTAMP"]),
         "different native observer or writer failure")
    head = latest_fleet()
    document = read(head)
    config = read(document["sole_next_observer"])
    sample = reference(Path(config["output"]))
    need(read(sample)["recorded_at_utc"] == config["not_before_utc"] == SAMPLED_AT
         and document["sole_next_timer"] == OBSERVER.removesuffix(".service") + ".timer",
         "different completed cadence sample")
    return dict(owner=owner, fleet=head, sample=sample, observer=observer, exit=event, exception=exception)


def census_fields(text):
    for anchor in (
        "after,extra=retry169.forecast(c, c.retry169, c.sampled_retry169, old)",
        "c.retry169 = retry169.observe()",
        "if retry_owner := retry169.census_owner(c.retry169):",
        "native_owners = dict(native_owners, retry169=retry_owner)",
        "need(retry169.identity(c.retry169) == retry169.identity(retry169.observe()),",
        "cap[retry169.FIELD] = c.retry169",
        "retry169.install(fleet, getattr(c, 'sampled_retry169', c.retry169))",
        "c.sampled_retry169 = observed['capacity'].get(retry169.FIELD, c.retry169)",
    ):
        replacement = re.sub(r"\bc\.retry169\b", "c.short_repair_retry169", anchor)
        replacement = replacement.replace("retry169=retry_owner", "short_repair_retry169=retry_owner")
        text = once(text, anchor, replacement)
    return text


def derive(revision, stopped, binding):
    active = read(stopped["owner"])
    ready = read(active["ready"])
    old = Path(ready["package"]["path"]).parent
    new = old.with_name("tools-cold168-retry5-failed166-v223-entry146")
    inherited = read_package(old, ready["package"]["sha256"])
    files = {name: entry for name, entry in inherited.items() if name != "SHA256SUMS"}

    def add(name, text):
        compile(text, name, "exec")
        files[name] = text.encode(), inherited.get(name, (None, 0o444))[1]

    add("status_cycle.py", census_fields(lift(files["status_cycle.py"][0].decode(), 222, 223)))
    transition = (HERE / "transition.py.in").read_text()
    for name, value in (("OWNER", stopped["owner"]), ("PACKAGE", ready["package"]),
                        ("READY", active["ready"]), ("RECOVERY", binding)):
        transition = once(transition, name + " = None", name + " = " + repr(value))
    add("transition_v223.py", transition)

    cutover = re.sub(r"(cutover|[vV])(221|222)(?!\d)", lambda match: match[1] + str(int(match[2])+1),
                     files["cutover222.py"][0].decode())
    ancestor = read(read(ready["old_owner"])["ready"])["package"]
    cutover = once(cutover, ancestor["sha256"], ready["package"]["sha256"])
    cutover = once(cutover, ready["old_owner"]["sha256"], stopped["owner"]["sha256"])
    cutover = once(cutover, '    need(still_old, "the recovered writer must be active for checkpoint handoff")',
                   '    need(not still_old, "the failed writer must be drained before recovery")')
    cutover = once(cutover, 'set(listed("timer", "active", "horizon-observer-root*")) == {proof["successor_timer"]}',
                   'not listed("timer", "waiting", "horizon-observer-*.timer")')
    add("cutover223.py", cutover)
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
        [sys.executable, "-IB", str(new / "status_cycle.py"), "--check-v223-handoff",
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
